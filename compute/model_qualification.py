"""Attended local Diffusers image/video execution with hash and device binding.

No weights or code are downloaded. Completion, finite output checks and
numerical-reference qualification are separate evidence categories.
"""
import argparse
from hashlib import file_digest,sha256
import json
import os
from pathlib import Path,PurePosixPath
import resource
import sys
from time import perf_counter

PIPELINES={'sd15':'StableDiffusionPipeline','sdxl':'StableDiffusionXLPipeline','flux':'FluxPipeline',
           'ltx-video':'LTXPipeline','wan':'WanPipeline','hunyuan':'HunyuanVideoPipeline'}


def validate(spec):
    if not isinstance(spec,dict) or spec.get('pipeline') not in PIPELINES or spec.get('precision') not in ('float16','float32'):
        raise ValueError('known pipeline and explicit FP16/FP32 required; BF16/FP8 are unsupported')
    for key,low,high in [('width',16,1024),('height',16,1024),('frames',1,129),('steps',1,100),('seed',0,2**32-1)]:
        if type(spec.get(key)) is not int or not low<=spec[key]<=high:raise ValueError('bounded '+key+' required')
    if spec['width']%8 or spec['height']%8:raise ValueError('spatial dimensions must be multiples of eight')
    if spec['width']*spec['height']*spec['frames']*12>256*1024**2:raise ValueError('decoded output exceeds bounded collector memory')
    if spec['pipeline'] in ('sd15','sdxl','flux') and spec['frames']!=1:raise ValueError('image pipelines generate one frame')
    if spec['pipeline']=='ltx-video' and (spec['frames']-1)%8:raise ValueError('LTX frame geometry must be 8n+1 for this prepared pathway')
    if not isinstance(spec.get('prompt'),str) or not 1<=len(spec['prompt'])<=4096:raise ValueError('bounded prompt required')
    for key in ('memory_budget_bytes','host_budget_bytes'):
        if type(spec.get(key)) is not int or spec[key]<=0:raise ValueError('explicit estimated '+key+' required')
    files=spec.get('files')
    if not isinstance(files,dict) or not files or len(files)>10000:raise ValueError('complete snapshot file/hash map required')
    for name,digest in files.items():
        path=PurePosixPath(name)
        if path.is_absolute() or '..' in path.parts or path.as_posix()!=name or '\\' in name or ':' in name:
            raise ValueError('unsafe snapshot member')
        if not isinstance(digest,str) or len(digest)!=64 or any(c not in '0123456789abcdef' for c in digest):raise ValueError('invalid file digest')
    if 'model_index.json' not in files:raise ValueError('model_index.json must be hash-bound')
    if not isinstance(spec.get('expected_versions'),dict) or set(spec['expected_versions'])!={'torch','diffusers'}:
        raise ValueError('explicit pinned Torch and Diffusers versions required')
    return spec


def snapshot(directory,spec):
    validate(spec)
    if directory.is_symlink() or not directory.is_dir():raise ValueError('regular local snapshot directory required')
    found={}
    for path in directory.rglob('*'):
        if path.is_symlink():raise ValueError('flatten snapshot symlinks before qualification')
        if not path.is_file():continue
        name=path.relative_to(directory).as_posix()
        if name not in spec['files'] or path.suffix.lower() in ('.py','.pkl','.pickle','.bin','.ckpt','.pt','.pth'):
            raise ValueError('unbound or executable/pickle snapshot file')
        with path.open('rb') as source:found[name]=file_digest(source,'sha256').hexdigest()
        if path.suffix=='.safetensors':
            with path.open('rb') as source:
                size=int.from_bytes(source.read(8),'little')
                if not 2<=size<=8*1024**2:raise ValueError('invalid safetensors header length')
                raw=source.read(size)
                if len(raw)!=size:raise ValueError('truncated safetensors header')
                tensors=json.loads(raw)
                for key,row in tensors.items():
                    if key!='__metadata__' and row.get('dtype') not in ('F16','F32','I64','I32','U8','BOOL'):
                        raise ValueError('unsupported checkpoint precision; no silent BF16 or FP8 conversion')
    if found!=spec['files']:raise ValueError('snapshot file inventory or SHA-256 differs')
    if (directory/'model_index.json').stat().st_size>65536:raise ValueError('model index exceeds bounds')
    index=json.loads((directory/'model_index.json').read_text())
    if index.get('_class_name')!=PIPELINES[spec['pipeline']]:raise ValueError('pipeline class differs from bound snapshot')
    for key,row in index.items():
        if not key.startswith('_') and isinstance(row,list) and len(row)==2 and row[0] not in ('diffusers','transformers',None):
            raise ValueError('custom checkpoint Python libraries are not admitted')
    return {'status':'PASS','scope':'STATIC_VERIFIED_LOCAL_SNAPSHOT','files':len(found),'model_execution':'NOT_RUN'}


def worker(directory,spec,output,ordinal,bdf,*,cpu=False):
    snapshot(directory,spec)
    if any(key.startswith('HSA_OVERRIDE_GFX_VERSION') for key in os.environ):raise ValueError('architecture overrides prohibited')
    import torch
    import diffusers
    if torch.__version__!=spec['expected_versions']['torch'] or diffusers.__version__!=spec['expected_versions']['diffusers']:
        raise ValueError('pinned framework versions differ')
    if cpu:
        if spec['precision']!='float32':raise ValueError('CPU reference pathway requires FP32')
        device=torch.device('cpu')
    else:
        if not torch.version.hip:raise ValueError('native ROCm Torch required')
        from rocm.torch_probe import select_device
        device=select_device(torch,ordinal,bdf)
        free,total=torch.cuda.mem_get_info(device)
        if spec['memory_budget_bytes']>free:raise ValueError('estimated working set exceeds measured free VRAM')
        torch.cuda.reset_peak_memory_stats(device)
    host_free=os.sysconf('SC_AVPHYS_PAGES')*os.sysconf('SC_PAGE_SIZE')
    if spec['host_budget_bytes']>host_free:raise ValueError('estimated host working set exceeds observed available RAM')
    if output.exists():raise ValueError('new output directory required')
    output.mkdir(mode=0o700)
    pipeline_class=getattr(diffusers,PIPELINES[spec['pipeline']])
    started=perf_counter()
    pipe=pipeline_class.from_pretrained(str(directory.resolve()),local_files_only=True,use_safetensors=True,torch_dtype=getattr(torch,spec['precision']))
    pipe.to(device)
    # Avoid CUDA-only fused attention backends; no global monkey patching.
    if hasattr(pipe,'enable_attention_slicing'):pipe.enable_attention_slicing('max')
    if hasattr(pipe,'vae') and hasattr(pipe.vae,'enable_tiling'):pipe.vae.enable_tiling()
    parameters=[p for component in pipe.components.values() if hasattr(component,'parameters') for p in component.parameters()]
    if any(p.device!=device for p in parameters):raise ValueError('component placement differs; no implicit CPU offload')
    if not cpu:torch.cuda.synchronize(device)
    load_seconds=perf_counter()-started
    generator=torch.Generator(device=device).manual_seed(spec['seed'])
    last=perf_counter();steps=[]
    def callback(pipeline,index,timestep,values):
        nonlocal last
        if not cpu:torch.cuda.synchronize(device)
        now=perf_counter();steps.append({'step':index,'seconds':now-last,'peak_vram_bytes':None if cpu else torch.cuda.max_memory_allocated(device)})
        last=now;return values
    args={'prompt':spec['prompt'],'height':spec['height'],'width':spec['width'],'num_inference_steps':spec['steps'],
          'generator':generator,'callback_on_step_end':callback,'output_type':'np'}
    video=spec['pipeline'] not in ('sd15','sdxl','flux')
    if video:args['num_frames']=spec['frames']
    started=perf_counter()
    from torch.nn.attention import SDPBackend,sdpa_kernel
    from .measure import Components
    observed={name:getattr(pipe,name) for name in ('text_encoder','text_encoder_2','text_encoder_3','transformer','unet')
              if isinstance(getattr(pipe,name,None),torch.nn.Module)}
    for name in ('encoder','decoder'):
        module=getattr(getattr(pipe,'vae',None),name,None)
        if isinstance(module,torch.nn.Module):observed['vae.'+name]=module
    with Components(observed,device,bdf=None if cpu else bdf) as timing:
        with torch.inference_mode(),sdpa_kernel(SDPBackend.MATH):result=pipe(**args)
    if not cpu:torch.cuda.synchronize(device)
    elapsed=perf_counter()-started
    import numpy as np
    pixels=np.asarray(result.images if hasattr(result,'images') else result.frames,dtype=np.float32)
    expected=(1,spec['frames'],spec['height'],spec['width'],3) if video else (1,spec['height'],spec['width'],3)
    if pixels.shape!=expected or not np.isfinite(pixels).all() or pixels.nbytes>256*1024**2:
        raise ValueError('generated tensor shape, finite values or output budget differs')
    if len(steps)!=spec['steps']:raise ValueError('incomplete per-step execution evidence')
    snapshot(directory,spec)
    np.save(output/'pixels.npy',pixels,allow_pickle=False)
    report={'schema':1,'status':'PASS','scope':'CPU_MODEL_EXECUTION' if cpu else 'GPU_MODEL_EXECUTION',
            'hardware_certification':'NOT_RUN','numerical_reference_validation':'NOT_RUN','model_qualification':'NOT_RUN',
            'output_validation':'finite exact geometry only; semantic quality unverified','cpu_fallback':cpu,
            'pipeline':spec['pipeline'],'precision':spec['precision'],'bdf':bdf,'hip_index':ordinal,
            'versions':{'torch':torch.__version__,'diffusers':diffusers.__version__},'load_seconds':load_seconds,
            'generation_seconds':elapsed,'seconds_per_frame':elapsed/spec['frames'],'step_timings':steps,
            'component_timings':timing.rows,'component_timing_coverage':'named module forwards only; model I/O, attention submodules and transfers are not separately timed',
            'peak_vram_bytes':None if cpu else torch.cuda.max_memory_allocated(device),
            'host_high_water_rss_bytes':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024,
            'gpu_utilization':None,'power_W':None,'energy_J':None,
            'output_sha256':sha256((output/'pixels.npy').read_bytes()).hexdigest(),'output_shape':list(pixels.shape)}
    report['request_sha256']=sha256(json.dumps(spec,sort_keys=True,allow_nan=False).encode()).hexdigest()
    (output/'result.json').write_text(json.dumps(report,indent=2)+'\n')
    return report


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('snapshot',type=Path);p.add_argument('manifest',type=Path)
    p.add_argument('--execute',action='store_true');p.add_argument('--cpu-reference',action='store_true');p.add_argument('--worker',action='store_true',help=argparse.SUPPRESS)
    p.add_argument('--stock-state',type=Path);p.add_argument('--hip-index',type=int);p.add_argument('--output',type=Path);p.add_argument('--attended',action='store_true')
    a=p.parse_args()
    try:
        if a.manifest.stat().st_size>4*1024**2:raise ValueError('manifest exceeds bounds')
        spec=json.loads(a.manifest.read_text());validate(spec)
        if not a.execute:result=snapshot(a.snapshot,spec)
        else:
            if a.output is None:raise ValueError('new output directory required')
            if a.cpu_reference:result=worker(a.snapshot,spec,a.output,None,None,cpu=True)
            else:
                from validation import stock
                from control.thermal import ThermalPolicy,SysfsSampler,KernelFaultMonitor,supervise
                if not a.attended or a.stock_state is None:raise ValueError('attended qualified Stock state required')
                state=stock.load(a.stock_state)
                if not stock.plan(state)['stock_baseline_complete']:raise ValueError('complete independent Stock baseline required')
                device=stock.selected_device(state);bdf=device.path.name
                if a.worker:result=worker(a.snapshot,spec,a.output,a.hip_index,bdf)
                else:
                    monitoring=state['monitoring_policy'];policy=ThermalPolicy.from_document(monitoring['document'],state['board'],device.fingerprint())
                    a.output.mkdir(mode=0o700)
                    command=[sys.executable,'-m','compute.model_qualification',str(a.snapshot.resolve()),str(a.manifest.resolve()),'--execute','--worker','--attended','--stock-state',str(a.stock_state.resolve()),'--hip-index',str(a.hip_index),'--output',str((a.output/'generated').resolve())]
                    result=supervise(command,3600,SysfsSampler(device,monitoring['tach'],KernelFaultMonitor(bdf)),policy,a.output)
        print(json.dumps(result,indent=2,allow_nan=False))
    except (OSError,ValueError,RuntimeError,ImportError) as exc:
        print(json.dumps({'status':'BLOCKED','reason':str(exc),'hardware_certification':'NOT_RUN'}));raise SystemExit(2)


if __name__=='__main__':main()
