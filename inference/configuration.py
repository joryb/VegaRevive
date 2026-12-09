"""Structured llama.cpp execution options; no shell or architecture overrides."""
import math


def arguments(spec,*,gpu=False):
    if not isinstance(spec,dict) or set(spec)-{'context','batch','gpu_layers','kv_precision','kv_on_cpu','tensor_split','split_mode'}:
        raise ValueError('unknown inference option')
    context=spec.get('context',256);batch=spec.get('batch',128);layers=spec.get('gpu_layers',999 if gpu else 0)
    for value,low,high in ((context,256,32768),(batch,1,512),(layers,0,999)):
        if type(value) is not int or not low<=value<=high:raise ValueError('inference option exceeds bounded range')
    if not gpu and layers!=0:raise ValueError('CPU reference must not request GPU layers')
    precision=spec.get('kv_precision','f16');cpu=spec.get('kv_on_cpu',False)
    if precision not in ('f16','f32') or type(cpu) is not bool:raise ValueError('explicit supported KV precision and placement required')
    result=['--ctx-size',str(context),'--batch-size',str(batch),'--gpu-layers',str(layers),
            '--cache-type-k',precision,'--cache-type-v',precision]
    if cpu:result.append('--no-kv-offload')
    if 'tensor_split' in spec or 'split_mode' in spec:
        weights=spec.get('tensor_split');mode=spec.get('split_mode','layer')
        if not gpu or mode!='layer' or not isinstance(weights,list) or not 2<=len(weights)<=4 or any(type(w) not in (int,float) or not math.isfinite(w) or not 0<w<=1000 for w in weights):
            raise ValueError('two to four positive bounded weights and qualified layer split path required')
        result+=['--split-mode','layer','--tensor-split',','.join(format(w,'.9g') for w in weights)]
    return result


def device_argument(devices, configuration, *, backend='vulkan'):
    import re
    prefix = {'vulkan': 'Vulkan', 'hip': 'ROCm'}.get(backend)
    if prefix is None or not isinstance(devices,list) or not 1<=len(devices)<=4:
        raise ValueError('one to four explicitly discovered GPU devices required')
    if any(not isinstance(d,dict) or not re.fullmatch(prefix+'[0-9]+',d.get('name','')) or not re.fullmatch(r'[0-9a-f]{4}:[0-9a-f]{2}:[01][0-9a-f]\.[0-7]',d.get('bdf','')) for d in devices):
        raise ValueError('exact backend names and canonical BDFs required')
    if len({d['bdf'] for d in devices})!=len(devices) or len({d['name'] for d in devices})!=len(devices):raise ValueError('ambiguous GPU device selection')
    arguments(configuration,gpu=True)
    weights=configuration.get('tensor_split')
    if (len(devices)>1 and (not weights or len(weights)!=len(devices))) or (len(devices)==1 and weights):
        raise ValueError('one explicit split weight per selected GPU required')
    return ','.join(d['name'] for d in devices)
