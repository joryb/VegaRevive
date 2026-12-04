"""Explicit row-scaled INT8 dequantization to FP32; no INT8 acceleration claim."""


def linear(x, weight, scales, *, output_chunk=64, allow_cpu=False, experimental_gpu=False):
    import torch
    if type(output_chunk) is not int or not 1<=output_chunk<=4096:raise ValueError('bounded output chunk required')
    if x.ndim<1 or weight.ndim!=2 or x.shape[-1]!=weight.shape[1] or scales.shape!=(weight.shape[0],):
        raise ValueError('row-scaled [output,input] weight and matching input dimensions required')
    if weight.dtype!=torch.int8 or scales.dtype!=torch.float32 or x.dtype not in (torch.float16,torch.float32):
        raise ValueError('INT8 weights, FP32 scales and FP16/FP32 activations required')
    if any(t.device!=x.device for t in (weight,scales)):raise ValueError('no implicit inter-device or CPU copies')
    if any(t.requires_grad for t in (x,scales)):raise ValueError('inference-only quantization adapter')
    if not torch.isfinite(scales).all() or not torch.all(scales>0):raise ValueError('finite positive row scales required')
    if x.device.type=='cpu':
        if not allow_cpu:raise ValueError('explicit CPU reference authorization required')
        backend='CPU_REFERENCE'
    else:
        from .operators import select
        import os
        if any(k.startswith('HSA_OVERRIDE_GFX_VERSION') for k in os.environ):raise ValueError('architecture spoofing prohibited')
        architecture=getattr(torch.cuda.get_device_properties(x.device),'gcnArchName','').split(':')[0] if torch.version.hip else None
        select('matmul',x.device.type,experimental_gpu=experimental_gpu,architecture=architecture)
        backend='HIP_FP32_DEQUANTIZATION'
    output=torch.empty((*x.shape[:-1],weight.shape[0]),device=x.device,dtype=torch.float32)
    for start in range(0,weight.shape[0],output_chunk):
        end=min(weight.shape[0],start+output_chunk)
        expanded=weight[start:end].float()*scales[start:end,None]
        output[...,start:end]=torch.matmul(x.float(),expanded.transpose(0,1))
    return output,{'backend':backend,'weight_encoding':'signed INT8 per-row scale, zero-point0',
                   'compute_precision':'float32','native_int8_acceleration':False,'cpu_fallback':x.device.type=='cpu',
                   'checkpoint_compatibility':'Generic primitive only; ConvRot/W6A8/NVFP4 layouts are NOT_IMPLEMENTED',
                   'hardware_certification':'NOT_RUN'}
