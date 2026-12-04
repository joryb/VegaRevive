"""Structured llama.cpp execution options; no shell or architecture overrides."""
import math


def arguments(spec,*,gpu=False):
    if not isinstance(spec,dict) or set(spec)-{'context','batch','gpu_layers','kv_precision','kv_on_cpu'}:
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
    return result
