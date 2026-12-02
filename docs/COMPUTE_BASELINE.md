# First stock-firmware compute baseline

The host used for Phase 1 is Ubuntu 24.04.5 with kernel `7.0.0-31-generic`.
The preflight reports Raven Ridge `1002:15dd` and no `1002:6860` device.
That PCI ID would be a candidate, so record the actual PCB identity and ROM
separately when hardware is available. Kernel, Mesa and ROCm candidate versions
belong in the validation record. Their presence alone cannot establish that
the installed libraries can dispatch gfx900 kernels.

ROCm's 6.4 release requirements list gfx900 as unsupported. TheRock's
development support page and cmake target registration include gfx900.
The checked source commits and separate admission gates are in
`rocm/candidates.json`. There is no validated newest stack yet. Pin the actual
binary artifacts after checking code objects and executing component tests.
Keep the stock Ubuntu AMDGPU and KFD as the starting point. Check native HIP
vector add, FP32/FP16 BLAS plus architecture-specific Tensile data, hipBLAS,
MIOpen, RCCL and PyTorch separately. Do not export an architecture override.

For an independent LLM baseline, build the pinned llama.cpp Vulkan target
with `inference/build-llama-vulkan.sh`. RADV detection, fixed-model CPU/GPU
correctness, prefill and decode measurements must be gathered on the target
board. Layer distribution is the initial multi-GPU candidate. Validate
per-GPU memory and measured transfer paths before treating combined capacity
as usable by any one workload.

For video, the first acceptance case should pin one Wan, HunyuanVideo or
LTX-Video model and a repeatable short generation at fixed seed, dimensions,
frame count and steps. Compare FP16 and verified quantized paths with the
same quality checks. Measure CPU offload, peak per-card VRAM and VAE tiling
separately. Baseline support for attention, BF16 fallback and quantized
kernels is pending component execution tests. Multi-GPU video and long-form
pipelines remain NOT_TESTED.

- [AMD ROCm 6.4 release requirements](https://rocm.docs.amd.com/projects/install-on-linux/en/docs-6.4.0/reference/system-requirements.html)
- [Pinned TheRock GPU status](https://github.com/ROCm/TheRock/blob/40538993b5132b6a9bf6c395ceba6472fec475e5/SUPPORTED_GPUS.md)
- [Pinned TheRock target registration](https://github.com/ROCm/TheRock/blob/40538993b5132b6a9bf6c395ceba6472fec475e5/cmake/therock_amdgpu_targets.cmake)
- [Pinned llama.cpp multi-GPU documentation](https://github.com/ggml-org/llama.cpp/blob/7d58ebd90fb169f49ef5c55c953ef8c8e1413096/docs/multi-gpu.md)
