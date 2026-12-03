"""Estimate video tensor memory for explicit per-card placements and execution stages."""

import argparse
from collections import defaultdict
import json
from pathlib import Path


def integer(value, name, low=0, high=2**50):
    if type(value) is not int or not low <= value <= high:
        raise ValueError(f"{name} must be an integer in [{low}, {high}]")
    return value


def plan(spec):
    geometry, model, capacity = (spec[key] for key in ("geometry", "model", "capacity_bytes"))
    width, height = (integer(geometry[name], name, 1, 4096) for name in ("width", "height"))
    frames = integer(geometry["frames"], "frames", 1, 2048)
    batch = integer(geometry["batch"], "batch", 1, 32)
    window = integer(geometry["attention_query_chunk"], "attention_query_chunk", 1, 2**22)
    heads = integer(model["heads"], "heads", 1, 512)
    spatial = integer(model["pixels_per_latent"], "pixels_per_latent", 1, 256)
    temporal = integer(model["frames_per_latent"], "frames_per_latent", 1, 64)
    hidden = integer(model["hidden_features"], "hidden_features", 1, 32768)
    tokens = ((width + spatial-1)//spatial * ((height + spatial-1)//spatial)
              * ((frames + temporal-1)//temporal))
    scalar = {"float16": 2, "float32": 4}[spec["precision"]]
    if set(capacity) == {"host"} or "host" not in capacity or not 2 <= len(capacity) <= 5:
        raise ValueError("provide host RAM and between one and four individually addressable devices")
    for dev, amount in capacity.items():
        integer(amount, f"{dev} free bytes", 1)
    phases = {"text_encode": defaultdict(int), "denoise": defaultdict(int), "decode": defaultdict(int)}
    factors = spec["placements"]
    if (not isinstance(factors, list) or not factors
            or {row["role"] for row in factors} != {"text_encoder", "transformer", "vae"}):
        raise ValueError("explicit placements for text encoder, each transformer slice and VAE required")
    seen = set()
    for row in factors:
        name, role, device = (row[key] for key in ("name", "role", "device"))
        if not isinstance(name, str) or not name or name in seen or device not in capacity:
            raise ValueError("unique placement names and declared devices required")
        seen.add(name)
        weights = integer(row["weights_bytes"], "weights_bytes", 1)
        staging = integer(row["host_copy_bytes"], "host_copy_bytes")
        fixed = integer(row["workspace_bytes"], "workspace_bytes")
        phase = {"text_encoder": "text_encode", "transformer": "denoise", "vae": "decode"}[role]
        phases[phase][device] += weights + fixed
        # Host copies remain resident across phases by design.
        for usage in phases.values():
            usage["host"] += staging
        if role == "transformer":
            # Eager inner products and probabilities are budgeted as two FP32 score
            # buffers. This assumes a real chunk-aware attention implementation.
            attention = batch * heads * min(window, tokens) * tokens * 8
            activations = batch * tokens * hidden * (3 * scalar + 4)
            phases[phase][device] += attention + activations
        elif role == "vae":
            phases[phase][device] += batch * width * height * frames * 3 * scalar
    phases["decode"]["host"] += batch * width * height * frames * 3
    reserve = {dev: integer(spec["reserve_bytes"][dev], f"{dev} reserve") for dev in capacity}
    peaks = {dev: max(usage[dev] for usage in phases.values()) + reserve[dev] for dev in capacity}
    return {"status": "ESTIMATE_FITS" if all(peaks[d] <= capacity[d] for d in capacity) else "ESTIMATE_EXCEEDS",
            "estimated": True, "gpu_execution": "NOT_RUN", "latent_tokens_per_sample": tokens,
            "peak_required_bytes": peaks, "headroom_bytes": {d: capacity[d] - peaks[d] for d in capacity},
            "stages": {name: dict(sorted(usage.items())) for name, usage in phases.items()},
            "assumptions": ["Prior phase weights are released; declared host copies remain resident.",
                            "Model-provided geometry and workspace values require measurement.",
                            "Attention chunking must be enabled by the actual backend.",
                            "Each transformer partition is charged its own attention and activation peak."]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    args = parser.parse_args()
    try:
        out = plan(json.loads(args.manifest.read_text()))
        print(json.dumps(out, indent=2))
        return 0 if out["status"] == "ESTIMATE_FITS" else 1
    except (ValueError, OSError, TypeError, KeyError) as exc:
        parser.exit(2, f"Video memory plan: {exc}\n")


if __name__ == "__main__":
    raise SystemExit(main())
