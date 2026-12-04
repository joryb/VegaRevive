# Native AI acceleration

The attended Stock baseline precedes model workloads. Native gfx900 builds
include the sustained tiled FP32 GEMM kernel, packed FP16/Q4 probe from
Phase 4, transfer collectors and five RCCL operations. Build, startup,
CPU execution and physical GPU execution are separate evidence categories.
No new GPU performance improvement has been measured.

The isolated TheRock candidate remains the existing pinned Torch build.
`compute.operators` adds query-chunked math attention, explicit KV query
offsets, grouped query heads, temporal causal Conv3D chunking and eager
Conv2D/Conv3D. Temporal chunks retain the preceding input frames and only
replicate the first global frame. Query chunks use global causal indices.
FP16 inputs accumulate through FP32 eager operations. No tensor-core,
native BF16 or FP8 capability is claimed. Chunked paths require inference
mode if any parameter has gradients enabled.

```sh
python3 -m inference.benchmark MODEL_CACHE --bin LLAMA_BIN --backend cpu --precision F32 --output NEW_REPORT
python3 -m inference.benchmark MODEL_CACHE --bin LLAMA_BIN --backend vulkan --pci PCI_BDF --precision Q4_0 --output NEW_REPORT
python3 -m inference.models model-memory.json
```

The benchmark uses the existing locked 1.2 MB GGUF fixture without a model
download. It records streamed content latency, prompt/generation rates,
startup including model load, token IDs and observed server VmHWM on Linux.
Power, energy and device telemetry remain unavailable unless collected by
a separate contemporaneous supervisor. HIP llama execution is explicitly
BLOCKED pending its native build and exact device mapper. The locked
fixture covers F32, F16, Q4_0, Q5_0 and Q8_0. K-quants and other model
architectures require separate weights and deterministic qualification.

Triton gfx900 lowering and torch.compile device execution remain unresolved.
The prior compiler failure remains recorded; eager alternatives do not
establish compiled-graph compatibility. `rocm/patch-registry.json` records
that no upstream patch was applied. Modern RCCL requiring HIP SONAME7 is
kept separate from the Noble HIP5 environment.
