"""Regular group Hadamard rotation with explicit eager FP32 execution.

The H4 Kronecker construction matches the pinned MIT ConvRot reference listed
in inference/comfy/upstream-lock.json. This is an operator, not an H3 loader.
"""
from .operators import run
from .quantized import linear


def rotate(x, group_size=256, *, allow_cpu=False, experimental_gpu=False):
    import torch
    if type(group_size) is not int or group_size not in (4,16,64,256,1024):raise ValueError('bounded power-of-four group required')
    if x.ndim<1 or x.shape[-1]%group_size or x.shape[-1]==0 or x.dtype not in (torch.float16,torch.float32):
        raise ValueError('FP16/FP32 features divisible by the rotation group required')
    if x.requires_grad or not bool(torch.isfinite(x).all()):raise ValueError('finite inference activations required')
    # Each normalized H4 is symmetric orthogonal. Apply its Kronecker factors
    # separately, avoiding a group_size squared dense rotation allocation.
    shape=x.shape;value=x.float().reshape(*shape[:-1],shape[-1]//group_size,group_size)
    h=torch.tensor([[1,1,1,-1],[1,1,-1,1],[1,-1,1,1],[-1,1,1,1]],device=x.device,dtype=torch.float32)*0.5
    stride=1
    while stride<group_size:
        grouped=value.reshape(*value.shape[:-1],group_size//(4*stride),4,stride).transpose(-1,-2)
        changed,_=run('matmul',grouped,h,allow_cpu=allow_cpu,experimental_gpu=experimental_gpu)
        value=changed.transpose(-1,-2).reshape(value.shape);stride*=4
    return value.reshape(shape)


def quantized_linear(x, rotated_weight, scales, *, group_size=256, output_chunk=64, allow_cpu=False, experimental_gpu=False):
    rotated=rotate(x,group_size,allow_cpu=allow_cpu,experimental_gpu=experimental_gpu)
    out,evidence=linear(rotated,rotated_weight,scales,output_chunk=output_chunk,allow_cpu=allow_cpu,experimental_gpu=experimental_gpu)
    return out,{**evidence,'rotation':'regular symmetric H4 Kronecker, FP32 accumulation',
                'rotation_group_size':group_size,'checkpoint_loader':'NOT_IMPLEMENTED',
                'model_compatibility':'NOT_RUN; independent synthetic tensor primitive only'}
