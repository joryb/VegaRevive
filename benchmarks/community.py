"""Offline llama-bench planning, imported evidence and controlled comparisons.

This extends inference.benchmark's bounded small-model correctness work. It does
not execute llama-bench (even --help can initialize its GPU backends), download
weights, change power limits or grant admission from imported evidence.
"""
import argparse
from copy import deepcopy
from hashlib import sha256
import json
import math
import os
from pathlib import Path
import re
import stat
import struct
from statistics import mean, median, stdev

from compute.opencl_probe import BDF

DIGEST=re.compile(r'[a-f0-9]{64}')
COMMIT=re.compile(r'[a-f0-9]{40}')
WORKLOADS={'PP512':(512,0),'PP2048':(2048,0),'TG128':(0,128),'TG512':(0,512)}
SOURCE_A_COMMIT='0d2927aeaa88b015471d2cb3c6879c17ee30d774'
MAX_JSON=8*1024**2
UNMODELED_RAW_CONTROLS=('cpu_mask','cpu_strict','poll','n_cpu_moe','main_gpu','tensor_buft_overrides',
                       'use_mmap','use_direct_io','embeddings','no_op_offload','no_host')


def canonical(value):
    return json.dumps(value,sort_keys=True,separators=(',',':'),allow_nan=False).encode()


def load(path,*,with_digest=False):
    """Portable, bounded regular JSON input; reject duplicate keys and NaNs."""
    path=Path(path)
    if path.is_symlink():raise ValueError('regular nonsymlink JSON input required')
    fd=os.open(path,os.O_RDONLY|getattr(os,'O_BINARY',0)|getattr(os,'O_NONBLOCK',0)|getattr(os,'O_NOFOLLOW',0))
    with os.fdopen(fd,'rb') as stream:
        if not stat.S_ISREG(os.fstat(stream.fileno()).st_mode):raise ValueError('regular JSON input required')
        raw=stream.read(MAX_JSON+1)
    if not raw or len(raw)>MAX_JSON:raise ValueError('bounded nonempty JSON input required')
    def pairs(items):
        out={}
        for key,value in items:
            if key in out:raise ValueError('duplicate JSON key')
            out[key]=value
        return out
    def constant(_):raise ValueError('nonfinite JSON number')
    value=json.loads(raw,object_pairs_hook=pairs,parse_constant=constant)
    # Also catches exponent overflow, including values inside ignored metadata.
    canonical(value)
    return (value,sha256(raw).hexdigest()) if with_digest else value


def integer(value,low,high,label):
    if type(value) is not int or not low<=value<=high:raise ValueError('invalid '+label)
    return value


def number(value,label,*,positive=False):
    if type(value) not in (int,float) or not math.isfinite(value) or value<0 or positive and value==0:
        raise ValueError('finite '+('positive ' if positive else 'nonnegative ')+label+' required')
    return value


def text(value,label):
    if not isinstance(value,str) or not 1<=len(value)<=1024 or any(ord(c)<32 for c in value):raise ValueError('bounded '+label+' required')
    return value


def digest(value,label):
    if not isinstance(value,str) or not DIGEST.fullmatch(value):raise ValueError('exact '+label+' SHA-256 required')
    return value


def provenance(value):
    """Validate exact declared bindings; these declarations are not observations."""
    if not isinstance(value,dict) or value.get('schema')!=1 or type(value['schema']) is not int:
        raise ValueError('benchmark provenance schema1 required')
    if value.get('hardware_certification','NOT_RUN')!='NOT_RUN':raise ValueError('imported evidence grants no certification')
    if set(value)-{'schema','backend','model','build','runtime','host','configuration','devices','offload','power','hardware_certification'}:
        raise ValueError('unknown benchmark provenance field')
    backend=value.get('backend')
    if backend not in ('cpu','hip','vulkan'):raise ValueError('explicit backend required')
    model=value['model'];files=model['files']
    text(model['repository'],'model repository');text(model['quantization'],'quantization')
    if not COMMIT.fullmatch(model['revision']):raise ValueError('exact model source revision required')
    digest(model['license_metadata_sha256'],'model license metadata')
    if model['license_review']!='OPERATOR_REVIEWED':raise ValueError('model-specific license review required')
    if not isinstance(files,list) or not 1<=len(files)<=64:raise ValueError('complete model shard inventory required')
    names=[]
    for row in files:
        name=text(row['file'],'model basename')
        if Path(name).name!=name or '/' in name or '\\' in name or name in ('.','..'):raise ValueError('model basename required')
        names.append(name);digest(row['sha256'],'model file');integer(row['bytes'],1,1024**4,'model bytes')
    if len(set(names))!=len(names):raise ValueError('duplicate model shard')
    build=value['build']
    if not COMMIT.fullmatch(build['llama_commit']):raise ValueError('exact llama commit required')
    for key in ('binary_sha256','compiler_sha256','help_sha256','receipt_sha256'):digest(build[key],key)
    text(build['compiler_version'],'compiler version')
    if not isinstance(build['flags'],list) or len(build['flags'])>128:raise ValueError('bounded build flags required')
    for flag in build['flags']:text(flag,'build flag')
    if build['flash_attention_syntax'] not in ('on-off','0-1'):raise ValueError('pinned CLI flash-attention syntax required')
    if build['device_separator'] not in ('/',','):raise ValueError('device-list syntax bound to captured help required')
    runtime=value['runtime'];text(runtime['version'],'runtime version');digest(runtime['manifest_sha256'],'runtime manifest')
    image=runtime['image_digest']
    if image is not None and (not isinstance(image,str) or not image.startswith('sha256:') or not DIGEST.fullmatch(image[7:])):
        raise ValueError('immutable image digest or explicit null required')
    host=value['host']
    for key in ('board','cpu_model','kernel_release','driver'):text(host[key],'observed '+key)
    integer(host['ram_bytes'],1,1024**4,'installed host RAM');digest(host['topology_sha256'],'host topology')
    config=value['configuration']
    if set(config)!={'threads','batch','ubatch','gpu_layers','flash_attention','split_mode','cache_type_k','cache_type_v','tensor_split'}:
        raise ValueError('exact supported benchmark configuration fields required')
    integer(config['threads'],1,512,'threads');integer(config['batch'],1,16384,'batch')
    integer(config['ubatch'],1,config['batch'],'ubatch');integer(config['gpu_layers'],0,9999,'requested GPU layers')
    if type(config['flash_attention']) is not bool or config['split_mode'] not in ('none','layer'):
        raise ValueError('explicit FA boolean and supported split mode required')
    for key in ('cache_type_k','cache_type_v'):
        if config[key] not in ('f16','f32','q8_0'):raise ValueError('explicit supported KV precision required')
    devices=value['devices']
    if not isinstance(devices,list) or len(devices)>4 or (not devices)!=(backend=='cpu'):
        raise ValueError('CPU without devices or one to four explicitly bound GPUs required')
    addresses=[];indices=[];runtime_names=[]
    for device in devices:
        address=device['bdf']
        if not isinstance(address,str) or not BDF.fullmatch(address) or device['architecture']!='gfx900':raise ValueError('exact native gfx900 BDF required')
        addresses.append(address);indices.append(integer(device['runtime_index'],0,255,'runtime index'))
        name=device['runtime_name']
        if not isinstance(name,str) or not re.fullmatch('[A-Za-z][A-Za-z0-9_-]{0,63}',name):raise ValueError('observed backend device name required')
        runtime_names.append(name)
        for key in ('fingerprint_sha256','firmware_sha256','binding_receipt_sha256'):digest(device[key],key)
        if device['firmware_foundation'] not in ('Stock','Pro','Hybrid','Universal'):raise ValueError('explicit firmware foundation required')
    if len(set(addresses))!=len(addresses) or len(set(indices))!=len(indices) or len(set(runtime_names))!=len(runtime_names):raise ValueError('duplicate device binding')
    split=config['tensor_split']
    if not isinstance(split,list) or len(split)!=len(devices) or any(number(v,'split weight',positive=True)<=0 for v in split):
        raise ValueError('one positive split weight per selected BDF required')
    for weight in split:
        try:packed=struct.unpack('f',struct.pack('f',weight))[0]
        except (OverflowError,struct.error):raise ValueError('split weights must fit runtime float32') from None
        if not math.isfinite(packed) or packed<=0:raise ValueError('positive finite float32 split weight required')
    if backend=='cpu' and config['gpu_layers']!=0:raise ValueError('CPU fixture cannot request offload')
    offload=value['offload'];digest(offload['log_sha256'],'offload log')
    integer(offload['observed_layers'],0,9999,'observed offloaded layers')
    if (backend=='cpu' and offload['observed_layers']!=0) or (backend!='cpu' and offload['observed_layers']==0):
        raise ValueError('GPU offload declaration must reject CPU fallback')
    if not isinstance(offload['per_device'],list):raise ValueError('explicit per-device observation list required')
    observed=[]
    for row in offload['per_device']:
        if row['bdf'] not in addresses:raise ValueError('offload evidence belongs to another device')
        observed.append(row['bdf']);integer(row['model_bytes'],0,1024**4,'per-device model bytes')
        digest(row['trace_sha256'],'per-device offload trace')
    if len(set(observed))!=len(observed):raise ValueError('duplicate per-device observation')
    power=value['power'];digest(power['policy_sha256'],'power policy')
    if power['scope'] not in ('UNAVAILABLE','GPU_PACKAGE_SENSOR_ESTIMATE','WALL_SYSTEM_METER'):raise ValueError('explicit power measurement scope required')
    if power['trace_sha256'] is not None:digest(power['trace_sha256'],'power trace')
    if (power['scope']=='UNAVAILABLE')!=(power['trace_sha256'] is None):raise ValueError('power scope and trace binding differ')
    # Retain the typed contract only; unknown top-level input is not forwarded.
    return deepcopy({key:value[key] for key in ('schema','backend','model','build','runtime','host','configuration','devices','offload','power')})


def configuration_arguments(config, names, separator, flash_syntax):
    """Render shared llama-bench settings for offline plans and live runs."""
    flash = config['flash_attention']
    flash_arg = ('on' if flash else 'off') if flash_syntax == 'on-off' else str(int(flash))
    argv = ['-t', str(config['threads']), '-b', str(config['batch']), '-ub', str(config['ubatch']),
            '-ngl', str(config['gpu_layers']), '-fa', flash_arg, '-ctk', config['cache_type_k'],
            '-ctv', config['cache_type_v'], '-sm', config['split_mode'],
            '-dev', separator.join(names) if names else 'none', '-nkvo', '0']
    if config['tensor_split']:
        argv += ['-ts', separator.join(format(weight, '.9g') for weight in config['tensor_split'])]
    return argv


def plan(declared,binary,model,repeats=5):
    declared=provenance(declared);integer(repeats,3,50,'repeat count')
    if not Path(binary).is_absolute() or not Path(model).is_absolute():raise ValueError('explicit absolute binary/model paths required')
    if Path(model).name!=declared['model']['files'][0]['file']:raise ValueError('planned model basename differs')
    config=declared['configuration']
    if declared['backend']=='cpu' and config['split_mode']=='none':
        raise ValueError('pinned c08d28d llama-bench cannot parse main_gpu=-1; explicitly declare CPU split_mode=layer with no devices and gpu_layers=0')
    settings = configuration_arguments(config, [d['runtime_name'] for d in declared['devices']],
                                       declared['build']['device_separator'], declared['build']['flash_attention_syntax'])
    commands=[]
    for name,(prompt,generation) in WORKLOADS.items():
        argv=[str(binary),'-m',str(model),'-p',str(prompt),'-n',str(generation),'-d','0','-r',str(repeats),'-o','json',
              *settings]
        commands.append({'workload':name,'argv':argv,'device_mapping':'REQUIRES_EXISTING_BDF_BOUND_SUPERVISOR'})
    return {'schema':1,'scope':'OFFLINE_BENCHMARK_PLAN','execution':'NOT_RUN','commands':commands,
            'provenance_sha256':sha256(canonical(declared)).hexdigest(),'warmup':'upstream default warmup; do not add --no-warmup',
            'repetitions':repeats,'requires_existing_attended_supervisor':True,'hardware_write_authority':False}


def integrate(samples,start,end,max_gap):
    """Trapezoidal integration only when same-clock samples bracket the window."""
    number(start,'window start');number(end,'window end');number(max_gap,'maximum gap',positive=True)
    if end<=start:raise ValueError('positive energy window required')
    if not isinstance(samples,list) or len(samples)<2:return None
    pairs=[]
    for row in samples:
        t=number(row[0],'sample timestamp');watts=row[1]
        if pairs and t<=pairs[-1][0]:raise ValueError('power timestamps must increase strictly')
        if watts is not None:number(watts,'watts')
        pairs.append((t,watts))
    if pairs[0][0]>start or pairs[-1][0]<end:return None
    total=0
    for (t0,p0),(t1,p1) in zip(pairs,pairs[1:]):
        left=max(start,t0);right=min(end,t1)
        if right<=left:continue
        if t1-t0>max_gap or p0 is None or p1 is None:return None
        a=p0+(p1-p0)*(left-t0)/(t1-t0);b=p0+(p1-p0)*(right-t0)/(t1-t0)
        total+=(a+b)*0.5*(right-left)
    return total


def energy(trace,declared,window,tokens):
    """Consume existing SysfsSampler records; never relabel ASIC power as board power."""
    declared=provenance(declared)
    unavailable={'status':'UNAVAILABLE','energy_J':None,'energy_per_token_J':None,'scope':declared['power']['scope'],
                 'reason':'missing trace or exact timed repetition window'}
    if trace is None or window is None:return unavailable
    if sha256(canonical(trace)).hexdigest()!=declared['power']['trace_sha256']:raise ValueError('power trace digest differs')
    if trace['scope']!=declared['power']['scope']:raise ValueError('power trace scope differs')
    start,end=window;integer(tokens,1,1000000,'energy token count');gap=trace['max_gap_seconds']
    if trace.get('clock')!='monotonic_same_host':raise ValueError('energy needs explicit shared monotonic clock')
    if trace['scope']=='WALL_SYSTEM_METER':
        series=[(r['monotonic'],r['power_W']) for r in trace['samples']]
        joules=integrate(series,start,end,gap)
    elif trace['scope']=='GPU_PACKAGE_SENSOR_ESTIMATE':
        totals=[];expected={d['bdf']:d['fingerprint_sha256'] for d in declared['devices']}
        if set(trace['devices'])!=set(expected):raise ValueError('power trace must cover exactly the selected BDFs')
        for bdf,fingerprint in expected.items():
            series=[]
            for row in trace['devices'][bdf]:
                if row['fingerprint']!=fingerprint:raise ValueError('power trace device fingerprint differs')
                if row.get('power_source') not in ('power1_average','power1_input'):raise ValueError('known hwmon power units/source required')
                raw=row.get('power_uW');series.append((row['monotonic'],None if raw is None else number(raw,'sensor microwatts')/1e6))
            totals.append(integrate(series,start,end,gap))
        joules=sum(totals) if totals and all(v is not None for v in totals) else None
    else:return unavailable
    if joules is None:return {**unavailable,'reason':'power samples do not continuously bracket the measured interval'}
    return {'status':'SAMPLED_ESTIMATE','energy_J':joules,'energy_per_token_J':joules/tokens,'scope':trace['scope'],
            'window_seconds':end-start,'start_monotonic':start,'end_monotonic':end,'completed_tokens':tokens,'hardware_sensor_timestamp':'UNAVAILABLE','method':'trapezoidal; bracketed same-clock window; no long-gap interpolation',
            'limitation':'GPU package sensors are not total-board/host/wall power; external window includes its own overhead.'}


def verify_configuration(row, config, names, depth=0):
    for field, expected in [('n_gpu_layers', config['gpu_layers']), ('n_threads', config['threads']),
                            ('n_batch', config['batch']), ('n_ubatch', config['ubatch']), ('n_depth', depth)]:
        if row.get(field) != expected or type(row[field]) is not int:
            raise ValueError('raw ' + field + ' differs from benchmark configuration')
    actual_fa = row.get('flash_attn')
    if type(actual_fa) not in (bool, int) or actual_fa not in (0, 1) or bool(actual_fa) != config['flash_attention']:
        raise ValueError('raw flash attention differs')
    for field, expected in [('type_k', config['cache_type_k']), ('type_v', config['cache_type_v']),
                            ('split_mode', config['split_mode'])]:
        if row.get(field) != expected:
            raise ValueError('raw ' + field + ' differs from benchmark configuration')
    if row.get('no_kv_offload') is not False:
        raise ValueError('protocol requires KV offload enabled')
    # The pinned producer prints '/' and rounds float32 weights to two decimals.
    if row.get('devices') != ('/'.join(names) or 'none'):
        raise ValueError('raw selected device names differ')
    try:
        printed_split = '/'.join(format(struct.unpack('f', struct.pack('f', value))[0], '.2f')
                                 for value in config['tensor_split']) or '0.00'
    except (OverflowError, struct.error):
        raise ValueError('split weights must fit runtime float32') from None
    if row.get('tensor_split') != printed_split:
        raise ValueError('raw rounded tensor split differs')


def normalize(raw,declared,*,trace=None,windows=None):
    declared=provenance(declared)
    if not isinstance(raw,list) or not raw or len(raw)>256:raise ValueError('bounded llama-bench JSON row array required')
    rows=[];seen=set();used_windows=[]
    for index,row in enumerate(raw):
        pair=(row['n_prompt'],row['n_gen'])
        if any(type(n) is not int for n in pair) or pair not in WORKLOADS.values():raise ValueError('separate exact PP/TG workload required')
        label=next(k for k,v in WORKLOADS.items() if v==pair)
        if label in seen:raise ValueError('one benchmark row per exact workload required')
        seen.add(label);tokens=sum(pair);samples=row['samples_ns']
        if not isinstance(samples,list) or not 3<=len(samples)<=50:raise ValueError('three to fifty measured repeats required')
        durations=[number(v,'sample nanoseconds',positive=True)/1e9 for v in samples]
        rates=[tokens/t for t in durations]
        supplied=row.get('build_commit')
        if not isinstance(supplied,str) or len(supplied)<7 or not declared['build']['llama_commit'].startswith(supplied):raise ValueError('raw llama build commit differs')
        if Path(row['model_filename']).name!=declared['model']['files'][0]['file']:raise ValueError('raw model basename differs')
        verify_configuration(row, declared['configuration'], [d['runtime_name'] for d in declared['devices']])
        backend_registry=text(row.get('backends'),'raw backend registry')
        expected_backend={'hip':'ROCm','vulkan':'Vulkan'}.get(declared['backend'])
        if expected_backend and expected_backend not in backend_registry.split(','):raise ValueError('raw backend registry lacks requested backend')
        aligned=None if windows is None else windows.get(label)
        if aligned is not None and (not isinstance(aligned,list) or len(aligned)!=len(samples)):raise ValueError('explicit per-repeat energy windows required')
        if aligned is not None:
            for n,window in enumerate(aligned):
                if not isinstance(window,(list,tuple)) or len(window)!=2:raise ValueError('start/end timestamps required for every repetition')
                start,end=(number(value,'repetition timestamp') for value in window)
                # samples_ns times the completed upstream workload, not the outer
                # process/model-load window. Allow only timestamp rounding error.
                if end<=start or abs((end-start)-durations[n])>max(.001,durations[n]*.0001):
                    raise ValueError('power window duration differs from timed benchmark repetition')
                if any(start<other_end and end>other_start for other_start,other_end in used_windows):
                    raise ValueError('power window reused or overlaps another benchmark repetition')
                used_windows.append((start,end))
        completed=row.get('completed_tokens', [tokens]*len(samples))
        if not isinstance(completed,list) or len(completed)!=len(samples) or any(type(n) is not int or n!=tokens for n in completed):
            raise ValueError('incomplete benchmark token counts cannot be normalized as completed workloads')
        energies=[energy(trace,declared,None if aligned is None else aligned[n],completed[n]) for n in range(len(samples))]
        rows.append({'workload':label,'throughput_kind':'PROMPT_PROCESSING_TOKENS_PER_SECOND' if pair[0] else 'SINGLE_SEQUENCE_GENERATION_TOKENS_PER_SECOND',
                     'tokens_per_repeat':tokens,'sample_seconds':durations,'sample_tokens_per_second':rates,
                     'mean_tokens_per_second':mean(rates),'median_tokens_per_second':median(rates),'sample_stddev_tokens_per_second':stdev(rates),
                     'pooled_tokens_per_second':tokens*len(samples)/sum(durations),'energy':energies})
        rows[-1]['raw_backend_registry']=backend_registry
        rows[-1]['producer_unmodeled_controls']={k:row[k] for k in UNMODELED_RAW_CONTROLS if k in row}
    if seen!=set(WORKLOADS):raise ValueError('complete PP512 PP2048 TG128 TG512 coverage required')
    return {'schema':1,'status':'STATIC_VERIFIED','scope':'IMPORTED_BENCHMARK_EVIDENCE','provenance':declared,
            'provenance_sha256':sha256(canonical(declared)).hexdigest(),'raw_json_sha256':sha256(canonical(raw)).hexdigest(),'measurements':rows,
            'selected_device_count':len(declared['devices']),'observed_participating_gpu_count':None,
            'identity_scope':'Exact declared artifact hashes and BDFs; imported JSON is not independent measurement authentication',
            'control_evidence':{'cross_checked_raw':['build_commit','model_filename','n_gpu_layers','n_threads','n_batch','n_ubatch',
                'flash_attn','type_k','type_v','split_mode','n_depth','no_kv_offload','devices','tensor_split'],
                'declaration_only':['model byte identity/license','runtime manifests','compiler/build hashes','host topology',
                    'physical BDF/firmware identity','observed offload layers','power policy'],
                'tensor_split_precision':'producer rounds float32 weights to two decimals; argv/provenance retains requested weights',
                'backend_registry':'registered backend names do not prove execution or per-GPU participation'},
            'numerical_correctness':'NOT_RUN_BY_LLAMA_BENCH_IMPORT','hardware_certification':'NOT_RUN','hardware_write_authority':False,
            'limitations':['PP, single-sequence TG and concurrent aggregate serving throughput are different metrics.',
                           'A positive offload declaration, allocation or selected-device count does not prove use of every GPU.',
                           'Internal repetitions are not independent host/firmware trials; no causal performance claim is granted.']}


def controls(record):
    p=provenance(record['provenance']);devices=[{k:d[k] for k in ('bdf','architecture','fingerprint_sha256','firmware_sha256','firmware_foundation')} for d in p['devices']]
    return {'backend':p['backend'],'model':p['model'],'host':p['host'],'devices':devices,
            'runtime':p['runtime'],'compiler':{k:p['build'][k] for k in ('compiler_version','compiler_sha256')},
            'llama_revision':p['build']['llama_commit'],'build_flags':p['build']['flags'],
            'build_artifact':{k:p['build'][k] for k in ('binary_sha256','receipt_sha256','help_sha256')},
            'producer_unmodeled_controls':{r['workload']:r.get('producer_unmodeled_controls',{}) for r in record['measurements']},
            'flash_attention':p['configuration']['flash_attention'],'offload':{k:p['configuration'][k] for k in ('gpu_layers','tensor_split','split_mode')},
            'observed_offload':{'layers':p['offload']['observed_layers'],'devices':[{k:r[k] for k in ('bdf','model_bytes')} for r in p['offload']['per_device']]},
            'power_policy':p['power']['policy_sha256'],'other_configuration':{k:v for k,v in p['configuration'].items() if k not in ('gpu_layers','tensor_split','split_mode','flash_attention')}}


def compare(a,b,factor):
    allowed={'runtime','compiler','llama_revision','flash_attention','offload','power_policy','firmware'}
    if factor not in allowed:raise ValueError('one explicit controlled factor required')
    # One continuous trace may cover several sequential runs, but the same
    # interval cannot account for energy spent on two distinct experiments.
    pa,pb=a['provenance']['power'],b['provenance']['power']
    if pa.get('trace_sha256') and pa.get('trace_sha256')==pb.get('trace_sha256'):
        intervals=lambda record:[(e['start_monotonic'],e['end_monotonic']) for row in record['measurements']
                                 for e in row['energy'] if e.get('energy_J') is not None]
        if any(x0<y1 and x1>y0 for x0,x1 in intervals(a) for y0,y1 in intervals(b)):
            raise ValueError('power trace interval reused across benchmark runs')
    left,right=controls(a),controls(b)
    changes=[k for k in left if left[k]!=right[k]]
    permitted={'offload':{'offload','observed_offload'},'firmware':{'devices'},
               'compiler':{'compiler','build_artifact'},'llama_revision':{'llama_revision','build_artifact'}}.get(factor,{factor})
    confounds=[k for k in changes if k not in permitted]
    # Firmware treatments may vary only the per-board firmware fields.
    if factor=='firmware':
        identity=lambda ds:[{k:d[k] for k in ('bdf','architecture','fingerprint_sha256')} for d in ds]
        if identity(left['devices'])!=identity(right['devices']):confounds.append('device_identity')
    results=[]
    if {x['workload'] for x in a['measurements']}!=set(WORKLOADS) or {x['workload'] for x in b['measurements']}!=set(WORKLOADS):
        raise ValueError('complete matching benchmark coverage required')
    for x in a['measurements']:
        y=next((row for row in b['measurements'] if row['workload']==x['workload']),None)
        if y is None or y['tokens_per_repeat']!=x['tokens_per_repeat'] or y['throughput_kind']!=x['throughput_kind']:
            raise ValueError('matching exact workload and throughput type required')
        for row in (x,y):number(row['mean_tokens_per_second'],'comparison throughput',positive=True)
        results.append({'workload':x['workload'],'descriptive_B_over_A':y['mean_tokens_per_second']/x['mean_tokens_per_second'] if left['model']==right['model'] else None})
    return {'schema':1,'status':'UNCONTROLLED' if confounds else 'CONTROLLED_INPUT_DECLARATIONS' if changes else 'NO_TREATMENT_CHANGE',
            'factor':factor,'changed_controls':changes,'confounds':sorted(set(confounds)),'ratios':results,
            'causal_speedup_established':False,'hardware_certification':'NOT_RUN','hardware_write_authority':False,
            'limitation':'Matched declarations permit an experiment review; imported timings do not prove causal attribution or physical qualification.'}


def main():
    parser=argparse.ArgumentParser(description=__doc__);commands=parser.add_subparsers(dest='action',required=True)
    p=commands.add_parser('plan');p.add_argument('provenance');p.add_argument('--binary',required=True);p.add_argument('--model',required=True);p.add_argument('--repeats',type=int,default=5)
    p=commands.add_parser('import');p.add_argument('provenance');p.add_argument('raw');p.add_argument('--power-trace');p.add_argument('--windows')
    p=commands.add_parser('compare');p.add_argument('left');p.add_argument('right');p.add_argument('--factor',required=True)
    args=parser.parse_args()
    try:
        if args.action=='plan':result=plan(load(args.provenance),args.binary,args.model,args.repeats)
        elif args.action=='import':result=normalize(load(args.raw),load(args.provenance),trace=load(args.power_trace) if args.power_trace else None,windows=load(args.windows) if args.windows else None)
        else:result=compare(load(args.left),load(args.right),args.factor)
        print(json.dumps(result,indent=2,allow_nan=False))
    except (OSError,ValueError,TypeError,KeyError,IndexError,OverflowError) as error:parser.exit(2,f'Community benchmark evidence: {error}\n')


if __name__=='__main__':main()
