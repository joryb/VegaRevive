"""Local H3 generation using PCI-bound stable-diffusion.cpp and stock monitoring."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import time

from control.thermal import supervise
from inference.comfy.models import acquire_pinned
from vegarevive.__main__ import gpu_workload, monitoring, private, read, save, selected_devices

LOCK = json.loads(Path(__file__).with_name('h3-lock.json').read_text())
GIB = 1024**3
DEFAULTS = dict(width=864, height=480, frames=107, seed=42, steps=20, model='fl2va',
                residency='disk', vram=12)


def validate(job):
    if not isinstance(job, dict) or job.keys() - (DEFAULTS.keys() | {'prompt','first','last','reference'}):
        raise ValueError('unexpected job fields')
    j = DEFAULTS | job
    for k, low, high in [('width',256,1376), ('height',256,1376), ('frames',5,362),
                         ('steps',1,60), ('seed',0,2147483647), ('vram',2,15)]:
        if type(j[k]) is not int or not low <= j[k] <= high:
            raise ValueError('invalid '+k)
    if j['width']%32 or j['height']%32 or j['width']*j['height']>1376*768 or (j['frames']-5)%17:
        raise ValueError('use dimensions divisible by 32 and 5 + 17*k frames')
    if not isinstance(j.get('prompt'),str) or not j['prompt'].strip() or len(j['prompt'])>4096 or '\0' in j['prompt']:
        raise ValueError('bounded prompt required')
    if j['model'] not in ('fl2va','ref2va') or j['residency'] not in ('disk','cpu'):
        raise ValueError('unsupported model or parameter storage')
    if ('last' in j and 'first' not in j) or ('reference' in j) != (j['model']=='ref2va') or ('reference' in j and ('first' in j or 'last' in j)):
        raise ValueError('use FL2VA for first/last or REF2VA for a reference')
    return j


def assets(model):
    for source in LOCK:
        for row in source['files']:
            name=row['path']
            if 'pruned' in name and '_'+model+'_' not in name:
                continue
            flag = '--diffusion-model' if 'pruned' in name else '--llm' if 'qwen' in name else '--audio-vae' if 'audio' in name else '--vae'
            yield flag, source, row


def digest(p):
    with p.open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()


def device_names(engine,backend,cards):
    if any(k.startswith('HSA_OVERRIDE_GFX_VERSION') or k in ('HIP_VISIBLE_DEVICES','ROCR_VISIBLE_DEVICES','CUDA_VISIBLE_DEVICES') for k in os.environ):
        raise ValueError('remove device or architecture overrides')
    out=subprocess.check_output([engine,'--list-devices'],text=True,timeout=60)
    helper=engine.with_name('vr-compute-devices')
    if helper.is_file():
        mapping=subprocess.check_output([helper],text=True,timeout=60)
        listed={line.split('\t')[0] for line in out.splitlines()}
        out='\n'.join('\t'.join([v[1],v[0],v[2]]) for line in mapping.splitlines()
                      if len(v:=line.split('\t'))==4 and v[0] in listed)
    result=[]
    for card in cards:
        ident=card['identity']
        if ident['vendor']!='0x1002' or ident['device'] not in ('0x6860','0x6861'):
            raise ValueError('expected a qualified Vega 10 board')
        pattern='Vulkan' if backend=='vulkan' else 'ROCm'
        names=[v[1] for line in out.splitlines() if len(v:=line.split('\t'))==3
               and v[0].lower()==ident['bdf'] and re.fullmatch(pattern+r'\d+',v[1])]
        if len(names)!=1 or names[0] in result:
            raise ValueError('no unique PCI match in sd-cli, use inference/build-h3.sh')
        result.extend(names)
    return result


def command(engine,j,names,models,d):
    backend='all='+names[0]
    if len(names)==2:
        backend+=',te='+names[1]+',vae='+names[1]
    argv=[str(engine),'-M','vid_gen','--backend',backend,'--params-backend',j['residency'],
          '--max-vram',','.join(f"{n}={j['vram']}" for n in names),'--mmap','--vae-tiling',
          '--attn-type','auto','--cfg-scale','1.0','--fps','24','--rng','cpu',
          '-p',j['prompt'],'-o',str(d/'raw.avi')]
    for k,flag in [('width','-W'),('height','-H'),('frames','--video-frames'),('steps','--steps'),('seed','--seed')]:
        argv += [flag,str(j[k])]
    for flag,_,row in assets(j['model']):
        path=models/row['path']
        if not path.is_file() or path.stat().st_size!=row['bytes'] or digest(path)!=row['sha256']:
            raise ValueError('missing or corrupt '+row['path'])
        argv += [flag,str(path)]
    for key,flag in [('first','--init-img'),('last','--end-img'),('reference','--ref-image')]:
        if key in j:
            argv += [flag,str(Path(j[key]).resolve(strict=True))]
    return argv


def encode(d,j):
    tmp=d/'checking.mp4'
    subprocess.run(['ffmpeg','-nostdin','-v','error','-xerror','-n','-i',d/'raw.avi',
                    '-map','0:v:0','-map','0:a:0','-c:v','libx264','-threads','2','-pix_fmt','yuv420p',
                    '-c:a','aac','-movflags','+faststart',tmp],check=True,timeout=900)
    streams=json.loads(subprocess.check_output(['ffprobe','-v','error','-count_frames','-show_streams',
                       '-of','json',tmp],timeout=180))['streams']
    v,a=streams
    seconds=j['frames']/24
    if (v['codec_type']!='video' or a['codec_type']!='audio' or int(v['nb_read_frames'])!=j['frames']
        or (v['width'],v['height'])!=(j['width'],j['height']) or int(a['nb_read_frames'])<1
        or any(abs(float(s['duration'])-seconds)>.085 or abs(float(s['start_time']))>.045 for s in streams)):
        raise ValueError('frame count, dimensions or AV timing mismatch')
    result=subprocess.run(['ffmpeg','-v','info','-xerror','-nostdin','-i',tmp,'-vf',
        'blackdetect=d=0.1:pix_th=0.05','-af','volumedetect','-f','null','-'],
        check=True,capture_output=True,text=True,timeout=180)
    peak=re.search(r'max_volume: (-?[\d.]+) dB',result.stderr)
    if not peak or float(peak[1]) < -70 or any(float(s)>=seconds*.9 for s in re.findall(r'black_duration:([\d.]+)',result.stderr)):
        raise ValueError('silent audio or nearly black clip')
    tmp.rename(d/'video.mp4')
    return dict(peak_db=float(peak[1]),video_seconds=float(v['duration']),audio_seconds=float(a['duration']))


def admit(args):
    cards=selected_devices(args.devices,args.backend)
    if len(cards) not in (1,2):
        raise ValueError('select one or two GPUs')
    if not 1<=args.ram<=int(Path('/proc/meminfo').read_text().split()[1])//(1024**2)-2:
        raise ValueError('set --ram to a positive RSS budget leaving at least 2 GiB for the OS')
    sampler,policy=monitoring(args.board_state,cards)
    names=device_names(args.engine,args.backend,cards)
    return cards,sampler,policy,names


def probe(args):
    cards,sampler,policy,names=admit(args)
    with gpu_workload(args.state,cards):
        for card,name in zip(cards,names):
            d=private(args.state/'h3'/('probe-'+str(time.time_ns())))
            result=supervise([str(args.engine.with_name('vr-h3-probe')),name,card['identity']['bdf']],
                             60,sampler,policy,d)
            if result['status']!='PASS':
                raise ValueError(f'GGML numerical check failed: {d}')
            print((d/'stdout.json').read_text())
    return names


def run(args,j,d):
    started=time.monotonic()
    report=dict(status='FAIL',job=j,backend=args.backend,devices=args.devices,gpu_execution='NOT_VERIFIED')
    try:
        probe(args)
        cards,sampler,policy,names=admit(args)
        report.update(assignment=names,engine_sha256=digest(args.engine),models=[r for _,_,r in assets(j['model'])])
        if shutil.disk_usage(d).free<2*GIB:
            raise ValueError('need 2 GiB output reserve')
        argv=command(args.engine,j,names,args.models,d)
        with gpu_workload(args.state,cards):
            peaks={}
            report['sampled_peaks']=peaks
            def observe():
                sample=sampler()
                for name,device in zip(names,sample['devices']):
                    m=peaks.setdefault(name,{})
                    for key,value in {**device['telemetry'],**device['temperatures_mC'],**device['clock_sensor_Hz'],
                                      'power_uW':device['power_uW']}.items():
                        if str(value).isdecimal():
                            m[key]=max(m.get(key,0),int(value))
                save(d/'live.json',sample)
                return sample
            result=supervise(argv,args.timeout,observe,policy,d,canceled=lambda:(d/'cancel').exists(),
                             memory_limit_bytes=args.ram*GIB,output_limit=4*1024**2)
        result.pop('recent_samples',None)
        report['engine']=result
        if result['status']!='PASS':
            raise ValueError(result['failure'] or 'sd-cli failed, inspect stderr.log')
        report['media']=encode(d,j)
        if not all(peaks[n].get('gpu_busy_percent',0)>0 for n in names):
            raise ValueError('output produced but missing GPU activity on selected device(s)')
        report['status']='PASS'
    except Exception as e:
        report['error']=str(e)
    finally:
        if (d/'cancel').exists():
            report['status']='CANCELED'
        report['seconds']=time.monotonic()-started
        save(d/'result.json',report)
        (d/'benchmark.md').write_text(f"# H3 {report['status']}\n\n{args.backend}, {j['frames']} frames, {report['seconds']:.2f}s elapsed. GPU attribution requires telemetry review.\n"+report.get('error',''))
    return report


def main():
    p=argparse.ArgumentParser()
    p.add_argument('action',choices=['check','fetch','generate','serve'])
    p.add_argument('--engine',type=Path,required=True)
    p.add_argument('--backend',choices=['hip','vulkan'],default='vulkan')
    p.add_argument('--devices',required=True)
    p.add_argument('--board-state',type=Path,action='append',required=True)
    p.add_argument('--state',type=Path,default=Path(os.environ.get('XDG_STATE_HOME',Path.home()/'.local/state'))/'vegarevive')
    p.add_argument('--models',type=Path,default=Path('/srv/vega/models/h3'))
    p.add_argument('--license-reviewed',action='store_true')
    p.add_argument('--model',choices=['fl2va','ref2va'],default='fl2va')
    p.add_argument('--job',type=Path)
    p.add_argument('--ram',type=int,default=24,help='process RSS cap in GiB')
    p.add_argument('--timeout',type=int,default=7200)
    p.add_argument('--port',type=int,default=8793)
    args=p.parse_args()
    args.state=private(args.state)
    args.engine=args.engine.resolve(strict=True)
    args.models=args.models.absolute()
    jobs=private(args.state/'h3')
    if args.action=='check':
        print(probe(args))
        return
    if not args.license_reviewed:
        p.error('confirm H3 license eligibility before use')
    if args.action=='fetch':
        probe(args)
        files=list(assets(args.model))
        args.models.mkdir(parents=True,exist_ok=True)
        needed=sum(max(0,r['bytes']-max(((args.models/(r['path']+s)).stat().st_size for s in ('','.partial') if (args.models/(r['path']+s)).is_file()),default=0)) for _,_,r in files)
        if shutil.disk_usage(args.models).free<needed+2*GIB:
            p.error('insufficient storage for pinned assets and reserve')
        for _,source,row in files:
            print(acquire_pinned(source,args.models,[row['path']],row['bytes'],license_reviewed=args.license_reviewed,download_models=True))
    elif args.action=='generate':
        if not args.job:
            p.error('--job required')
        j=validate(json.loads(args.job.read_text()))
        d=private(jobs/str(time.time_ns()))
        print(d,flush=True)
        result=run(args,j,d)
        print(json.dumps(result))
        return int(result['status']!='PASS')
    else:
        from inference.h3_api import serve
        serve(args,jobs)


if __name__=='__main__':
    try:
        raise SystemExit(main())
    except Exception as error:
        raise SystemExit('BLOCKED: '+str(error))
