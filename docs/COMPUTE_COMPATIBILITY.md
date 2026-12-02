# Ubuntu 24.04 compute compatibility

| Component | Status | Evidence or gate |
| --- | --- | --- |
| Ubuntu AMDGPU/KFD | PASS on host enumeration only | Raven Ridge is visible. MI25 stock initialization and KFD queue dispatch BLOCKED. |
| LLVM native target | PASS compile-only | Ubuntu Clang 18.1.3 emitted a relocatable `EM_AMDGPU` object with gfx900 ELF flags. |
| HIP and HSA | BLOCKED | Need matching native runtime, MI25 and BDF-bound numerical test. |
| rocBLAS, hipBLAS, Tensile | BLOCKED | Verify gfx900 kernels and test FP32/FP16 numerics independently. |
| MIOpen, rocFFT, RCCL | BLOCKED | Component versions and runtime correctness pending. |
| PyTorch and Transformers | NOT_RUN | Require verified gfx900 framework kernels, device dispatch and fixed outputs. |
| RADV / Vulkan | BLOCKED on MI25 | Vulkan probe compiled and checked 64 FP32 outputs on the Mesa CPU fixture. Explicit PCI BDF selection is implemented for MI25/WX device IDs. |
| llama.cpp CLI, server and bench | PASS build/startup only | Built the pinned commit from `rocm/candidates.json` with the isolated Ubuntu package lock. CLI/server version checks and benchmark help succeeded. No model ran. |
| Ollama, ComfyUI, Wan, HunyuanVideo, LTX-Video | NOT_RUN | Component and fixed-workload correctness pending. |

AMD identifies ROCm 4.5 as the final officially supported MI25 release.
This is historical support and supplies no modern Ubuntu compatibility claim.
[AMD ROCm 4.5 release notes](https://github.com/ROCm/ROCm/blob/rocm-4.5.2/README.md#amd-instinct-mi25-end-of-life)

TheRock lists gfx900 as build-passing in its dev matrix, with sanity and
release columns unmarked. That cannot certify HIP, rocBLAS, RCCL or PyTorch
on this board. See the pinned version records and earlier compute baseline.
`inference/stage-vulkan-noble.sh NEW_DIRECTORY` stages exact Ubuntu package
versions with SHA-256 checks, then builds pinned upstream source in that
directory. No system package is installed. The production installer remains
gated pending hardware validation.
[TheRock GPU status](https://github.com/ROCm/TheRock/blob/40538993b5132b6a9bf6c395ceba6472fec475e5/SUPPORTED_GPUS.md)

The first configure found Vulkan and glslc but failed on SPIRV-Headers.
The final lock includes the verified Ubuntu SPIRV-Headers package. The
final build passed. The benchmark executable reported no supported GPU in
the CPU-fixture environment, so no inference performance was recorded.
[Build log](../benchmarks/phase2/llama-vulkan-build.log)
