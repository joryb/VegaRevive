"""Explicit H3 video-VAE padding semantics, using eager FP32 accumulation.

No model code or weights are loaded. Ordinary causal convolution fixtures use
replicated context; the pinned H3 VAE uses zero temporal and reflected spatial
padding. These adapters deliberately keep the two meanings separate.
"""
from .operators import run


def causal_conv3d(x, weight, bias, *, temporal_chunk=8, allow_cpu=False, experimental_gpu=False):
    import torch
    import torch.nn.functional as F
    # Use the common dispatcher for device/precision admission, without executing
    # its different temporal padding rule.
    from .operators import select
    if x.ndim!=5 or weight.ndim!=5 or bias.shape!=(weight.shape[0],) or weight.shape[1]!=x.shape[1]:raise ValueError('NCTHW input and compatible dense convolution required')
    if any(t.device!=x.device or t.dtype!=x.dtype or t.requires_grad for t in (x,weight,bias)):raise ValueError('same-device same-precision inference tensors required')
    if x.dtype not in (torch.float16,torch.float32) or type(temporal_chunk) is not int or not 1<=temporal_chunk<=128:raise ValueError('FP16/FP32 and bounded temporal chunk required')
    if any(s<=0 for s in x.shape) or any(not 1<=s<=15 for s in weight.shape[2:]) or any(s%2!=1 for s in weight.shape[3:]):raise ValueError('nonempty tensors and bounded odd spatial kernels required')
    arch=None
    if x.device.type=='cuda' and torch.version.hip:
        import os
        if any(k.startswith('HSA_OVERRIDE_GFX_VERSION') for k in os.environ):raise ValueError('architecture overrides prohibited')
        arch=getattr(torch.cuda.get_device_properties(x.device),'gcnArchName','').split(':')[0]
    backend=select('conv3d',x.device.type,allow_cpu=allow_cpu,experimental_gpu=experimental_gpu,architecture=arch)
    if any(not bool(torch.isfinite(t).all()) for t in (x,weight,bias)):raise ValueError('finite operands required')
    kt,kh,kw=weight.shape[2:];ph,pw=kh//2,kw//2
    if ph>=x.shape[3] or pw>=x.shape[4]:raise ValueError('reflect padding requires larger spatial input')
    out=[]
    for start in range(0,x.shape[2],temporal_chunk):
        end=min(x.shape[2],start+temporal_chunk);context=max(0,start-kt+1)
        part=x[:,:,context:end].float()
        if ph or pw:part=F.pad(part,(pw,pw,ph,ph,0,0),mode='reflect')
        missing=kt-1-(start-context)
        if missing:part=F.pad(part,(0,0,0,0,missing,0),mode='constant',value=0)
        out.append(F.conv3d(part,weight.float(),bias.float()))
    result=torch.cat(out,dim=2).to(x.dtype)
    if not bool(torch.isfinite(result).all()):raise ValueError('nonfinite convolution result')
    return result,{'backend':backend,'temporal_padding':'zero, front only','spatial_padding':'reflect',
                   'temporal_chunk':temporal_chunk,'accumulation':'float32','model_execution':'NOT_RUN','gpu_certification':'NOT_RUN'}


def frame_group_norm(x, weight, bias, *, groups=1, eps=1e-6, allow_cpu=False, experimental_gpu=False):
    import torch
    if x.ndim!=5 or weight.shape!=(x.shape[1],) or bias.shape!=weight.shape:raise ValueError('NCTHW and channel affine parameters required')
    if any(t.device!=x.device or t.dtype!=x.dtype or t.requires_grad for t in (x,weight,bias)):raise ValueError('same-device same-precision inference tensors required')
    b,c,t,h,w=x.shape
    values=x.permute(0,2,1,3,4).reshape(b*t,c,h,w)
    normalized,evidence=run('group_norm',values.float(),groups=groups,eps=eps,allow_cpu=allow_cpu,experimental_gpu=experimental_gpu)
    result=normalized.float()*weight.float().reshape(1,c,1,1)+bias.float().reshape(1,c,1,1)
    return result.reshape(b,t,c,h,w).permute(0,2,1,3,4).to(x.dtype),{**evidence,'statistics':'per frame; time is merged into batch','model_execution':'NOT_RUN'}
