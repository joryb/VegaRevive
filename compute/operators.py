"""Explicit eager AMD/CPU operator dispatch without changing global PyTorch behavior."""

from dataclasses import dataclass
import math
import os


@dataclass(frozen=True)
class Operation:
    arguments: int
    status: str = "EXPERIMENTAL"
    precision: tuple = ("float32", "float16")
    accumulation: str = "float32"


REGISTRY = {
    "matmul": Operation(2),
    "bmm": Operation(2),
    "softmax": Operation(1),
    "rms_norm": Operation(2),
    "layer_norm": Operation(2),
    "rope_half_split": Operation(3),
    "gelu": Operation(1),
    "silu": Operation(1),
    "causal_attention": Operation(3),
    "causal_gqa": Operation(3),
    "causal_conv3d": Operation(3),
    "group_norm": Operation(1),
    "chunked_attention": Operation(3),
    "chunked_causal_conv3d": Operation(3),
    "conv2d": Operation(3),
    "conv3d": Operation(3),
}


def capabilities():
    return {name: {"cpu": "explicit_eager", "gfx900": entry.status, "gpu_backend": "pytorch_rocm_eager",
                   "native_gpu_execution": "NOT_RUN", "architecture": "gfx900", "precisions": list(entry.precision),
                   "accumulation": entry.accumulation, "fallback": "none",
                   "memory": "FP32 promotion can require a temporary copy of each FP16 operand"}
            for name, entry in REGISTRY.items()}


def select(name, device, backend=None, *, allow_cpu=False, experimental_gpu=False, architecture=None):
    if name not in REGISTRY:
        raise ValueError(f"unsupported operator: {name}")
    if device == "cpu" and allow_cpu and backend in (None, "cpu-eager"):
        return "cpu-eager"
    if device == "cuda" and architecture == "gfx900" and experimental_gpu and backend in (None, "rocm-eager"):
        return "rocm-eager"
    raise ValueError("requested backend is unavailable or requires explicit permission for this device")


def run(name, *tensors, backend=None, allow_cpu=False, experimental_gpu=False, groups=1, eps=1e-5,
        query_chunk=128, query_offset=0, causal=True, temporal_chunk=8):
    import torch
    import torch.nn.functional as nn
    from torch.nn.attention import SDPBackend, sdpa_kernel

    entry = REGISTRY.get(name)
    if entry is None or len(tensors) != entry.arguments or any(not isinstance(t, torch.Tensor) for t in tensors):
        raise ValueError("unsupported operator or incorrect tensor arguments")
    principal = tensors[0]
    if any(t.device != principal.device or t.dtype != principal.dtype for t in tensors):
        raise ValueError("operator inputs require the same dtype and device")
    if principal.dtype not in (torch.float32, torch.float16):
        raise ValueError("operator precision must be float32 or float16")
    if type(groups) is not int or groups < 1 or type(eps) not in (int, float) or not math.isfinite(eps) or eps <= 0:
        raise ValueError("invalid normalization configuration")
    arch = None
    if principal.device.type == "cuda" and torch.version.hip:
        if any(key.startswith("HSA_OVERRIDE_GFX_VERSION") for key in os.environ):
            raise ValueError("architecture overrides are unsupported")
        arch = getattr(torch.cuda.get_device_properties(principal.device), "gcnArchName", "").split(":")[0]
    selected = select(name, principal.device.type, backend,
                      allow_cpu=allow_cpu, experimental_gpu=experimental_gpu, architecture=arch)
    values = [tensor.float() for tensor in tensors]
    x = values[0]
    if name == "matmul":
        output = torch.matmul(*values)
    elif name == "bmm":
        output = torch.bmm(*values)
    elif name == "softmax":
        output = torch.softmax(x, dim=-1)
    elif name in ("rms_norm", "layer_norm"):
        weight = values[1]
        if weight.ndim != 1 or not x.ndim or x.shape[-1] != weight.numel():
            raise ValueError("normalization weight must match the final dimension")
        output = (x * torch.rsqrt(x.square().mean(dim=-1, keepdim=True) + eps) * weight
                  if name == "rms_norm" else nn.layer_norm(x, weight.shape, weight, eps=eps))
    elif name == "rope_half_split":
        if not x.ndim or x.shape[-1] % 2 or x.shape[-1] == 0 or values[1].shape != values[2].shape:
            raise ValueError("rotary requires an even final dimension and matching sin and cos tables")
        first, second = x.chunk(2, dim=-1)
        cos, sin = values[1:]
        if tuple(torch.broadcast_shapes(first.shape, cos.shape)) != first.shape:
            raise ValueError("rotary tables cannot enlarge the activation shape")
        output = torch.cat((first * cos - second * sin, second * cos + first * sin), dim=-1)
    elif name in ("gelu", "silu"):
        output = nn.gelu(x) if name == "gelu" else nn.silu(x)
    elif name in ("causal_attention", "causal_gqa", "chunked_attention"):
        q, k, v = values
        if (any(t.ndim != 4 for t in values) or not all(t.size(-2) > 0 for t in values)
                or q.size(0) != k.size(0) or q.size(0) != v.size(0)
                or k.size(-3) != v.size(-3) or k.size(-3) < 1 or q.size(-3) < 1
                or k.size(-2) != v.size(-2) or q.size(-1) != k.size(-1)
                or q.size(-1) < 1 or v.size(-1) < 1
                or (q.size(-3) != k.size(-3) if name == "causal_attention" else q.size(-3) % k.size(-3))):
            raise ValueError("invalid attention batch, head or feature dimensions")
        if name == "chunked_attention":
            if torch.is_grad_enabled() and any(t.requires_grad for t in tensors):
                raise ValueError("chunked inference requires inference_mode or gradients disabled")
            if (type(query_chunk) is not int or not 1 <= query_chunk <= 4096 or type(causal) is not bool
                    or type(query_offset) is not int or query_offset < 0
                    or (causal and query_offset + q.size(-2) > k.size(-2))):
                raise ValueError("bounded query chunks and valid global query offset required")
            repeats = q.size(-3) // k.size(-3)
            if repeats != 1:
                k, v = k.repeat_interleave(repeats, dim=-3), v.repeat_interleave(repeats, dim=-3)
            chunks = []
            keys = torch.arange(k.size(-2), device=x.device)
            for begin in range(0, q.size(-2), query_chunk):
                end = min(begin + query_chunk, q.size(-2))
                scores = torch.matmul(q[..., begin:end, :], k.transpose(-1, -2)) / math.sqrt(q.size(-1))
                if causal:
                    queries = torch.arange(query_offset + begin, query_offset + end, device=x.device)
                    scores.masked_fill_(keys[None, :] > queries[:, None], -float("inf"))
                chunks.append(torch.matmul(torch.softmax(scores, dim=-1), v))
            output = torch.cat(chunks, dim=-2)
        else:
            with sdpa_kernel(SDPBackend.MATH):
                output = nn.scaled_dot_product_attention(*values, is_causal=True, enable_gqa=name == "causal_gqa")
    elif name in ("causal_conv3d", "chunked_causal_conv3d"):
        if x.ndim != 5 or values[1].ndim != 5 or any(dim < 1 for dim in (*x.shape, *values[1].shape)):
            raise ValueError("expected NCDHW input and 3D filters")
        temporal, height, width = values[1].shape[-3:]
        if height % 2 != 1 or width % 2 != 1:
            raise ValueError("spatial kernels must be odd for symmetric output padding")
        if name == "chunked_causal_conv3d":
            if torch.is_grad_enabled() and any(t.requires_grad for t in tensors):
                raise ValueError("chunked inference requires inference_mode or gradients disabled")
            if type(temporal_chunk) is not int or not 1 <= temporal_chunk <= 256:
                raise ValueError("bounded temporal chunk size required")
            chunks = []
            for begin in range(0, x.size(2), temporal_chunk):
                end = min(begin + temporal_chunk, x.size(2))
                source = x[:, :, max(0, begin - temporal + 1):end]
                missing = max(0, temporal - 1 - begin)
                if missing:
                    source = nn.pad(source, (0, 0, 0, 0, missing, 0), mode="replicate")
                chunks.append(nn.conv3d(source, *values[1:], padding=(0, height//2, width//2)))
            output = torch.cat(chunks, dim=2)
        else:
            output = nn.conv3d(nn.pad(x, (0, 0, 0, 0, temporal-1, 0), mode="replicate"),
                               *values[1:], padding=(0, height//2, width//2))
    elif name in ("conv2d", "conv3d"):
        output = (nn.conv2d if name == "conv2d" else nn.conv3d)(*values, groups=groups)
    else:
        output = nn.group_norm(x, groups, eps=eps)
    if output.device != principal.device:
        raise RuntimeError("operator unexpectedly changed devices")
    return output.to(principal.dtype), {"operator": name, "backend": selected, "device": str(principal.device),
                                       "precision": str(principal.dtype), "fallback": False}
