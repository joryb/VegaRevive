"""Run bounded eager PyTorch checks from the isolated environment."""

import argparse
import ctypes
from importlib import import_module
import json
import math
import os
from pathlib import Path
import re
import sys
import sysconfig

TORCH_VERSION = "2.12.0+rocm10.1.0a20260823"
BDF = re.compile(r"[0-9a-f]{4}:[0-9a-f]{2}:[0-9a-f]{2}\.[0-7]")


class Blocked(RuntimeError):
    pass


def select_device(torch, ordinal, bdf):
    if os.geteuid() == 0 or type(ordinal) is not int or ordinal < 0 or not BDF.fullmatch(bdf):
        raise Blocked("use an unprivileged user and an explicit nonnegative HIP index and full BDF")
    from control.access import inspect_device
    access = inspect_device(bdf)
    if access['status'] != 'ACCESSIBLE' or access['kfd']['status'] != 'PASS':
        raise Blocked("selected GPU requires its own accessible render node and separate KFD access")
    pci = Path("/sys/bus/pci/devices") / bdf
    if not pci.exists() or [(pci / key).read_text().strip() for key in ("vendor", "device")] != ["0x1002", "0x6860"]:
        raise Blocked("BDF does not identify an enumerated Stock MI25")
    if ordinal >= torch.cuda.device_count():
        raise Blocked("HIP device index unavailable")
    arch = getattr(torch.cuda.get_device_properties(ordinal), "gcnArchName", "").split(":")[0]
    if arch != "gfx900":
        raise Blocked("selected PyTorch device does not report native gfx900")
    from importlib.util import find_spec
    spec = find_spec('_rocm_sdk_core')
    if spec is None or not spec.submodule_search_locations:
        raise Blocked('isolated TheRock HIP runtime package is missing')
    core = Path(next(iter(spec.submodule_search_locations))) / 'lib/libamdhip64.so.7'
    hip = ctypes.CDLL(str(core))
    hip.hipDeviceGetPCIBusId.argtypes = (ctypes.POINTER(ctypes.c_char), ctypes.c_int, ctypes.c_int)
    hip.hipDeviceGetPCIBusId.restype = ctypes.c_int
    observed = ctypes.create_string_buffer(32)
    if hip.hipDeviceGetPCIBusId(observed, len(observed), ordinal) != 0 or observed.value.decode("ascii") != bdf:
        raise Blocked("HIP device index resolves to a different PCI address")
    if inspect_device(bdf) != access:
        raise Blocked('device identity or accessibility changed during runtime selection')
    return torch.device("cuda", ordinal)


def pattern(torch, shape, salt, device, dtype):
    values = [((i * (2 * salt + 1) + salt) % 31 - 15) / 17 for i in range(math.prod(shape))]
    return torch.tensor(values, device=device, dtype=dtype).reshape(shape)


def metrics(torch, actual, reference, atol, rtol):
    reference = torch.tensor(reference, dtype=torch.float64)
    observed = actual.detach().cpu().to(torch.float64)
    if observed.shape != reference.shape or not bool(torch.isfinite(observed).all()):
        return {"status": "FAIL", "elements": observed.numel()}
    differences = (observed - reference).abs()
    return {"status": "PASS" if bool((differences <= (atol + rtol * reference.abs())).all()) else "FAIL",
            "elements": observed.numel(), "max_abs_error": differences.max().item(), "atol": atol, "rtol": rtol}


def exercise(torch, device):
    # Reuse the independently computed scalar references used by the NumPy fixture.
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    fixture = import_module("video-generation.operators")
    import torch.nn.functional as nn
    from torch.nn.attention import SDPBackend, sdpa_kernel

    results = {}
    left = torch.tensor([[1, 2], [3, 4]], device=device, dtype=torch.float32)
    right = torch.tensor([[5, 6], [7, 8]], device=device, dtype=torch.float32)
    results["fp32_matmul"] = metrics(torch, left @ right, [[19, 22], [43, 50]], 0, 0)
    for precision, (atol, rtol) in fixture.PRECISIONS.items():
        dtype = getattr(torch, precision)
        q, k, v = [pattern(torch, (1, 2, 5, 4), salt, device, dtype) for salt in (2, 3, 5)]
        with sdpa_kernel(SDPBackend.MATH):
            output = nn.scaled_dot_product_attention(q.float(), k.float(), v.float(), is_causal=True).to(dtype)
        reference = fixture.attention_reference(*[t.cpu().tolist() for t in (q, k, v)], causal=True)
        results[f"{precision}_causal_attention"] = metrics(torch, output, reference, atol, rtol)

        latent = pattern(torch, (1, 2, 4, 5, 4), 7, device, dtype)
        weights = pattern(torch, (3, 2, 3, 3, 3), 8, device, dtype)
        bias = pattern(torch, (3,), 9, device, dtype)
        padded = nn.pad(latent.float(), (0, 0, 0, 0, 2, 0), mode="replicate")
        decoded = nn.conv3d(padded, weights.float(), bias.float(), padding=(0, 1, 1)).to(dtype)
        reference = fixture.conv3d_reference(*[t.cpu().tolist() for t in (latent, weights, bias)])
        results[f"{precision}_causal_conv3d"] = metrics(torch, decoded, reference, atol, rtol)
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--hip-index", type=int)
    parser.add_argument("--pci")
    args = parser.parse_args()
    scope = "gfx900_torch_eager" if args.pci else "cpu_torch_eager"
    try:
        if any(name.startswith("HSA_OVERRIDE_GFX_VERSION") for name in os.environ):
            raise Blocked("remove architecture overrides")
        if (args.pci is None) != (args.hip_index is None):
            raise Blocked("specify both the PCI BDF and HIP index")
        import torch
        if torch.__version__ != TORCH_VERSION or not torch.version.hip or sys.prefix == sys.base_prefix:
            raise Blocked("use the pinned ROCm PyTorch candidate from an isolated environment")
        torch.set_num_threads(1)
        device = select_device(torch, args.hip_index, args.pci) if args.pci else torch.device("cpu")
        with torch.inference_mode():
            checks = exercise(torch, device)
        passed = all(row["status"] == "PASS" for row in checks.values())
        report = {"status": "PASS" if passed else "FAIL", "scope": scope,
                  "torch": str(torch.__version__), "hip_build_version": torch.version.hip,
                  "gpu_execution": "PASS" if passed and args.pci else "FAIL" if args.pci else "NOT_RUN",
                  "gpu_visible": torch.cuda.is_available(), "pci": args.pci, "checks": checks}
    except (Blocked, ImportError) as exc:
        report = {"status": "BLOCKED", "scope": scope, "reason": str(exc), "gpu_execution": "NOT_RUN"}
    except (RuntimeError, OSError, ValueError) as exc:
        report = {"status": "FAIL", "scope": scope, "reason": str(exc),
                  "gpu_execution": "FAIL" if args.pci else "NOT_RUN"}
    print(json.dumps(report, allow_nan=False))
    return {"PASS": 0, "FAIL": 1, "BLOCKED": 2}[report["status"]]


if __name__ == "__main__":
    raise SystemExit(main())
