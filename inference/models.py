"""Explicit per-layer LLM memory estimates; no automatically unified multi-GPU VRAM."""
import argparse
import json
from pathlib import Path
from compute.opencl_probe import BDF


def positive(value,name,zero=False):
    if type(value) is not int or not (0 if zero else 1)<=value<=2**50:raise ValueError(f'invalid {name}')
    return value


def plan(spec):
    if not isinstance(spec,dict) or spec.get('family') not in ('llama','qwen','mistral','deepseek','other'):
        raise ValueError('explicit supported model family required')
    weights=spec['layer_weight_bytes'];cards=spec['devices'];context=positive(spec['context_tokens'],'context')
    batch=positive(spec['batch'],'batch');heads=positive(spec['kv_heads'],'KV heads');dim=positive(spec['head_dimension'],'head dimension')
    scalar={'float16':2,'float32':4}.get(spec['kv_precision'])
    if scalar is None:raise ValueError('only explicit F16/F32 KV cache encodings are budgeted')
    if not isinstance(weights,list) or not 1<=len(weights)<=256 or not isinstance(cards,list) or not 1<=len(cards)<=8:
        raise ValueError('explicit per-layer weights and one to eight cards required')
    for weight in weights:positive(weight,'layer weights')
    if spec.get('partition','layer')!='layer':raise ValueError('tensor and pipeline execution need separately qualified backends')
    allocated=set();identities=set();rows=[]
    per_layer_kv=2*context*batch*heads*dim*scalar
    for card in cards:
        identity=card['bdf'];layers=card['layers']
        if not isinstance(identity,str) or not BDF.fullmatch(identity) or identity in identities or not isinstance(layers,list) or not layers:
            raise ValueError('unique card identity and nonempty layer allocation required')
        identities.add(identity)
        if any(type(i) is not int or not 0<=i<len(weights) or i in allocated for i in layers) or len(set(layers))!=len(layers):
            raise ValueError('layer allocations overlap or are out of bounds')
        allocated.update(layers)
        capacity=positive(card['free_bytes'],'card free bytes');workspace=positive(card['workspace_bytes'],'workspace',True)
        reserve=positive(card['reserve_bytes'],'reserve');extra=positive(card['nonlayer_weight_bytes'],'nonlayer weights',True)
        required=sum(weights[i] for i in layers)+len(layers)*per_layer_kv+workspace+reserve+extra
        rows.append({'bdf':identity,'layers':layers,'estimated_required_bytes':required,'available_bytes':capacity,
                     'estimated_headroom_bytes':capacity-required,'status':'ESTIMATE_FITS' if required<=capacity else 'ESTIMATE_EXCEEDS'})
    if allocated!=set(range(len(weights))):raise ValueError('every layer must be placed exactly once')
    return {'status':'ESTIMATE_FITS' if all(r['status']=='ESTIMATE_FITS' for r in rows) else 'ESTIMATE_EXCEEDS',
            'estimated':True,'devices':rows,'kv_bytes_per_layer':per_layer_kv,'unified_memory':False,
            'model_execution':'NOT_RUN','assumptions':['Explicit weight sizes, workspace, allocator reserve and runtime measurements are required.',
                'Layer placement capability does not establish backend implementation, PCIe performance or model correctness.']}


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('manifest',type=Path);a=p.parse_args()
    try:print(json.dumps(plan(json.loads(a.manifest.read_text())),indent=2))
    except (ValueError,KeyError,TypeError,OSError) as exc:p.exit(2,f'Model memory plan: {exc}\n')


if __name__=='__main__':main()
