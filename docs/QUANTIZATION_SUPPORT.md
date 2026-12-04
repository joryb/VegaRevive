# Quantization and precision

Native Vega10 BF16, FP8, NVFP4 or matrix-core-style INT8 acceleration is not
claimed. Available gfx900 code objects and source-level integer instructions do
not qualify an entire model or library dispatch path.

compute.quantized.linear implements signed INT8 per-output-row scaling with
zero-point0. It expands output-row chunks to FP32 and executes FP32 matmul on
the explicitly selected device. CPU execution requires allow_cpu=True; a GPU
path requires native ROCm/gfx900 discovery and experimental admission. No input
is silently moved between devices. Positive finite scales, dimensions, precision,
chunk size and inference-only usage are checked.

CPU numerical tests compare noncontiguous inputs and multiple chunk sizes against
an independent full-dequantization reference. This proves the primitive only.
ConvRot rotations, W6A8 activation encoding, NVFP4/AWQ blocks, LoRA residual
contracts and mixed BF16 conditioning are not implemented by this function.
It must not be inserted as a replacement checkpoint loader without establishing
the exact format and numerical contracts. FP32 expansion increases bandwidth and
workspace; quantized storage does not imply faster execution.

The existing small GGUF locks and llama benchmarks cover their explicit fixture
formats. Other GGUF quantizations require separate model hashes, execution and
numerical qualification. CPU results never become MI25 throughput measurements.
