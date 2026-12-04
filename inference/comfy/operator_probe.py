"""Compare generated CPU tensors against pinned upstream operator code, no weights."""
import argparse
from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import sys
from .planner import lock


def compare(source, convrot_reference, output):
    source=Path(source);reference=Path(convrot_reference);output=Path(output)
    if output.exists():raise ValueError('new evidence path required')
    spec=lock();commit=next(r['commit'] for r in spec['repositories'] if r['repository']=='Comfy-Org/ComfyUI')
    staged=json.loads((source/'VEGAREVIVE-SOURCE.json').read_text())
    if staged['commit']!=commit:raise ValueError('pinned source required')
    inputs={}
    for name in ('comfy/ldm/minimax/vae.py','comfy/ldm/minimax/audio_vae.py'):
        value=sha256((source/name).read_bytes()).hexdigest()
        if value!=staged['files'][name]:raise ValueError('upstream source hash differs')
        inputs[name]=value
    repo=next(r for r in spec['repositories'] if r['repository']=='DrBearJew/ComfyUI-INT8-Fast-ROCM-ConvRot')
    record=next(r for r in repo['files'] if r['path']=='convrot.py')
    if sha256(reference.read_bytes()).hexdigest()!=record['sha256']:raise ValueError('pinned ConvRot reference hash differs')
    inputs['convrot.py']=record['sha256']
    # Explicitly initialize Comfy's CPU branch before importing its operators.
    sys.argv=[sys.argv[0],'--cpu'];sys.path.insert(0,str(source.resolve()))
    import comfy.options
    comfy.options.enable_args_parsing()
    from comfy.cli_args import args
    if not args.cpu:raise ValueError('upstream CPU-only admission failed')
    import torch
    import torch.nn.functional as F
    from comfy.ldm.minimax.vae import CausalConv3d,TemporalIsolatedGroupNorm
    from comfy.ldm.minimax.audio_vae import snake
    from compute.h3_operators import causal_conv3d,frame_group_norm
    from compute.convrot import rotate
    torch.set_num_threads(1)
    loader=importlib.util.spec_from_file_location('vr_pinned_convrot_reference',reference)
    module=importlib.util.module_from_spec(loader);loader.loader.exec_module(module)
    measurements=[]
    def check(name,actual,expected):
        torch.testing.assert_close(actual,expected,rtol=1e-5,atol=2e-6)
        measurements.append({'name':name,'status':'PASS','elements':actual.numel(),
                             'max_abs_error':float((actual-expected).abs().max()),'rtol':1e-5,'atol':2e-6})
    with torch.inference_mode():
        weight=(torch.arange(162,dtype=torch.float32).reshape(3,2,3,3,3)%17-8)/53;bias=torch.tensor([0.1,0,-0.1])
        conv=CausalConv3d(2,3,(3,3,3),padding=1);conv.weight.copy_(weight);conv.bias.copy_(bias)
        for frames in (1,2,7):
            x=(torch.arange(2*frames*5*6,dtype=torch.float32).reshape(1,2,frames,5,6)%29-14)/31
            expected=conv(x)
            for chunk in (1,3,8):
                actual,_=causal_conv3d(x,weight,bias,temporal_chunk=chunk,allow_cpu=True)
                check(f'h3_causal_zero_reflect_T{frames}_chunk{chunk}',actual,expected)
        norm=TemporalIsolatedGroupNorm(1,2,eps=1e-6).requires_grad_(False);norm.weight.copy_(torch.tensor([1.5,0.5]));norm.bias.copy_(torch.tensor([0.25,-0.1]))
        actual,_=frame_group_norm(x,norm.weight,norm.bias,allow_cpu=True);check('per_frame_group_norm',actual,norm(x))
        audio=torch.linspace(-4,4,101).reshape(1,1,101);alpha=torch.tensor(0.7);beta=torch.tensor(1.3)
        check('audio_snake',audio+torch.sin(alpha*audio).square()/(beta+1e-9),snake(audio.clone(),alpha,beta))
        for group in (4,16,64,256):
            activation=(torch.arange(6*group,dtype=torch.float32).reshape(2*group,3).T%31-15)/17
            expected=module.rotate_activation(activation.contiguous(),module.build_hadamard(group),group)
            check(f'convrot_group{group}',rotate(activation,group,allow_cpu=True),expected)
    report={'schema':1,'status':'PASS','scope':'CPU_UPSTREAM_OPERATOR_COMPARISON','torch':torch.__version__,
            'comfy_commit':commit,'convrot_commit':repo['commit'],'input_sha256':inputs,'measurements':measurements,
            'gpu_execution':'NOT_RUN','h3_model_compatibility':'NOT_RUN','model_weights_downloaded':False,
            'source_finding':'H3 video VAE requires zero front temporal padding and reflected spatial padding; generic replicated temporal padding is not equivalent'}
    output.write_text(json.dumps(report,indent=2)+'\n');return report


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--source',type=Path,required=True);p.add_argument('--convrot-reference',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args()
    compare(a.source,a.convrot_reference,a.output)


if __name__=='__main__':main()
