"""Check bounded CPU attention and causal Conv3d against scalar references."""

import argparse
import hashlib
import json
import math
from pathlib import Path


NUMPY_VERSION = "2.1.2"
PRECISIONS = {"float32": (1e-6, 1e-6), "float16": (2e-4, 5e-4)}
SOURCE = "https://github.com/Lightricks/LTX-Video/blob/50f0aef1297574a4b29acbdb874e3a363a6d5f2e/ltx_video/models/"


def attention_reference(queries, keys, values, *, causal):
    output = []
    for q_batch, k_batch, v_batch in zip(queries, keys, values, strict=True):
        heads = []
        for q_head, k_head, v_head in zip(q_batch, k_batch, v_batch, strict=True):
            frames = []
            for time, query in enumerate(q_head):
                count = time + 1 if causal else len(k_head)
                scores = [math.fsum(a * b for a, b in zip(query, key, strict=True)) / math.sqrt(len(query))
                          for key in k_head[:count]]
                peak = max(scores)
                weights = [math.exp(score - peak) for score in scores]
                denominator = math.fsum(weights)
                frames.append([math.fsum(weight * element for weight, element in zip(weights, column, strict=True))
                               / denominator for column in zip(*v_head[:count], strict=True)])
            heads.append(frames)
        output.append(heads)
    return output


def conv3d_reference(source, weights, bias):
    channels = len(source[0])
    frames, height, width = len(source[0][0]), len(source[0][0][0]), len(source[0][0][0][0])
    kernel_t, kernel_y, kernel_x = len(weights[0][0]), len(weights[0][0][0]), len(weights[0][0][0][0])
    output = []
    for batch in source:
        decoded = []
        for filters, offset in zip(weights, bias, strict=True):
            volume = []
            for frame in range(frames):
                plane = []
                for row in range(height):
                    line = []
                    for column in range(width):
                        products = [offset]
                        for channel in range(channels):
                            for t, frame_filter in enumerate(filters[channel]):
                                input_frame = max(0, frame + t - kernel_t + 1)
                                for y, row_filter in enumerate(frame_filter):
                                    input_row = row + y - kernel_y // 2
                                    for x, weight in enumerate(row_filter):
                                        input_col = column + x - kernel_x // 2
                                        if 0 <= input_row < height and 0 <= input_col < width:
                                            products.append(batch[channel][input_frame][input_row][input_col] * weight)
                        line.append(math.fsum(products))
                    plane.append(line)
                volume.append(plane)
            decoded.append(volume)
        output.append(decoded)
    return output


def attention(np, queries, keys, values, *, causal):
    dtype = queries.dtype
    q, k, v = (array.astype(np.float32, copy=False) for array in (queries, keys, values))
    scores = (q @ k.swapaxes(-1, -2)) * np.float32(1 / math.sqrt(q.shape[-1]))
    if causal:
        mask = np.triu(np.ones(scores.shape[-2:], dtype=bool), k=1)
        scores = np.where(mask, -np.inf, scores)
    weights = np.exp(scores - np.max(scores, axis=-1, keepdims=True))
    weights /= weights.sum(axis=-1, keepdims=True)
    return (weights @ v).astype(dtype, copy=False)


def conv3d(np, source, weights, bias):
    kernel_t, kernel_y, kernel_x = weights.shape[-3:]
    padded = np.pad(source.astype(np.float32, copy=False),
                    ((0, 0), (0, 0), (kernel_t - 1, 0), (0, 0), (0, 0)), mode="edge")
    padded = np.pad(padded, ((0, 0), (0, 0), (0, 0), (kernel_y // 2,) * 2, (kernel_x // 2,) * 2))
    windows = np.lib.stride_tricks.sliding_window_view(padded, weights.shape[-3:], axis=(2, 3, 4))
    output = np.einsum("bctyxdhw,ocdhw->botyx", windows, weights.astype(np.float32, copy=False))
    output += bias.astype(np.float32, copy=False)[None, :, None, None, None]
    return output.astype(source.dtype, copy=False)


def conv3d_chunks(np, source, weights, bias, chunk_frames):
    history = weights.shape[-3] - 1
    chunks = []
    for start in range(0, source.shape[2], chunk_frames):
        offset = max(start - history, 0)
        window = source[:, :, offset:start + chunk_frames]
        chunks.append(conv3d(np, window, weights, bias)[:, :, start - offset:])
    return np.concatenate(chunks, axis=2)


def pattern(np, shape, salt, dtype):
    indices = np.arange(math.prod(shape)).reshape(shape)
    return (((indices * (2 * salt + 1) + salt) % 31 - 15) / 17).astype(dtype)


def compare(np, actual, reference, precision):
    atol, rtol = PRECISIONS[precision]
    expected = np.asarray(reference, dtype=np.float64)
    finite = bool(np.isfinite(actual).all() and np.isfinite(expected).all())
    checked = actual.shape == expected.shape and actual.dtype == np.dtype(precision) and finite
    difference = np.abs(actual.astype(np.float64) - expected) if checked else None
    return {"status": "PASS" if checked and np.all(difference <= atol + rtol * np.abs(expected)) else "FAIL",
            "shape": list(actual.shape), "elements": actual.size, "output_dtype": str(actual.dtype),
            "max_abs_error": float(difference.max()) if checked else None, "atol": atol, "rtol": rtol}


def evaluate(np, precision):
    q, k = (pattern(np, (2, 2, 6, 4), salt, precision) for salt in (2, 3))
    values = pattern(np, (2, 2, 6, 3), 5, precision)
    q_values, k_values, v_values = (array.tolist() for array in (q, k, values))
    full_attention = attention(np, q, k, values, causal=False)
    causal_attention = attention(np, q, k, values, causal=True)
    changed_values = values.copy()
    changed_values[:, :, 4:] += 1
    causal_changed = attention(np, q, k, changed_values, causal=True)
    full_changed = attention(np, q, k, changed_values, causal=False)

    latent = pattern(np, (2, 2, 5, 5, 4), 7, precision)
    filters = pattern(np, (3, 2, 3, 3, 3), 8, precision)
    bias = pattern(np, (3,), 9, precision)
    decoded = conv3d(np, latent, filters, bias)
    reference = conv3d_reference(latent.tolist(), filters.tolist(), bias.tolist())
    changed_latent = latent.copy()
    changed_latent[:, :, 3:] += 1
    decoded_changed = conv3d(np, changed_latent, filters, bias)

    attention_is_causal = (np.array_equal(causal_attention[:, :, :4], causal_changed[:, :, :4])
                           and not np.array_equal(full_attention[:, :, :4], full_changed[:, :, :4]))
    conv_is_causal = (np.array_equal(decoded[:, :, :3], decoded_changed[:, :, :3])
                      and not np.array_equal(decoded[:, :, 3:], decoded_changed[:, :, 3:]))
    return {
        "full_attention": compare(np, full_attention,
                                  attention_reference(q_values, k_values, v_values, causal=False), precision),
        "causal_attention": compare(np, causal_attention,
                                    attention_reference(q_values, k_values, v_values, causal=True), precision),
        "causal_attention_prefix": {"status": "PASS" if attention_is_causal else "FAIL"},
        "causal_conv3d": compare(np, decoded, reference, precision),
        "causal_conv3d_prefix": {"status": "PASS" if conv_is_causal else "FAIL"},
        **{f"causal_conv3d_chunks_{size}": compare(np, conv3d_chunks(np, latent, filters, bias, size), reference,
                                                   precision) for size in (1, 2, 4)},
    }


def report(np):
    if np.__version__ != NUMPY_VERSION:
        raise ValueError(f"fixture requires NumPy {NUMPY_VERSION}; found {np.__version__}")
    modes = {precision: evaluate(np, precision) for precision in PRECISIONS}
    passes = all(result["status"] == "PASS" for mode in modes.values() for result in mode.values())
    return {"schema": 1, "status": "PASS" if passes else "FAIL", "scope": "CPU_OPERATOR_FIXTURE",
            "gpu_execution": "NOT_RUN", "model_execution": "NOT_RUN", "backend": "NumPy",
            "backend_version": np.__version__, "accumulator_dtype": "float32", "reference_dtype": "float64",
            "fixture_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(), "precisions": modes,
            "provenance": [SOURCE + "autoencoders/causal_conv3d.py",
                           SOURCE + "transformers/attention.py", "https://pypi.org/project/numpy/2.1.2/"]}


def main():
    argparse.ArgumentParser(description=__doc__).parse_args()
    try:
        import numpy as np

        results = report(np)
    except (ImportError, ValueError) as exc:
        results = {"status": "BLOCKED", "scope": "CPU_OPERATOR_FIXTURE", "gpu_execution": "NOT_RUN",
                   "model_execution": "NOT_RUN", "reason": str(exc)}
    print(json.dumps(results, sort_keys=True, indent=2, allow_nan=False))
    return {"PASS": 0, "FAIL": 1, "BLOCKED": 2}[results["status"]]


if __name__ == "__main__":
    raise SystemExit(main())
