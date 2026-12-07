# Phase10 native compute and workload evidence matrix

The matrix reconciles exact retained pins and receipt scope. All physical MI25
compute, model generation and multi-GPU performance remain **NOT_RUN**. A
successful source build, imported report, CPU fixture or host startup cannot
establish BDF-bound GPU dispatch. No architecture spoof or global driver change
is part of this workstream.

The historical columns below describe saved Phase2–9 evidence. New Phase10
startup/relocation experiments must have their own receipts and remain separate
from those prior outcomes. This reconciliation itself runs no model or GPU.

| Path / exact retained pin | Retained source/build evidence | Retained host startup / CPU evidence | Native MI25 / model gate |
|---|---|---|---|
| Noble HIP `5.7.1-3`, HSA `5.7.1-2build1`, Clang `17.0.6-9ubuntu1` | Native gfx900 HSA ELF build and embedding PASS | Phase3 isolated HIP version API startup PASS | Exact BDF/KFD access and 1,048,576 FP32 addition comparisons NOT_RUN |
| Noble rocBLAS `5.5.1+dfsg-5`, hipBLAS `5.5.1-4` | Retained gfx900 code objects and linked SGEMM probes | Phase3 library/version/hipBLAS startup PASS | Dispatch and full FP32/FP16 numerical comparison NOT_RUN; static kernel presence does not cover every dependent algorithm |
| TheRock ROCm `10.1.0a20260823`; Torch and gfx900 device wheel `2.12.0+rocm10.1.0a20260823` | Exact wheel sizes/digests; sampled native gfx900 headers from five device packs | Phase3 import and five eager CPU checks PASS; later separate CPU operator suite18 PASS | MI25 eager dispatch, MIOpen coverage and per-card correctness NOT_RUN; Triton/torch.compile unqualified |
| Matching TheRock development `10.1.0a20260823` | Phase9 development staging and HIP llama compilation PASS; original wheel digest locked | Phase9 no HIP llama startup | Matching runtime/library resolution and relocation separate from compilation; see Phase10 startup receipts when produced |
| llama.cpp `7d58ebd90fb169f49ef5c55c953ef8c8e1413096`, HIP | Phase9 cli/bench/server build PASS; all143 recognized linked-library HIP objects native gfx900 HSA ABI4 | No Phase9 HIP startup or inference | GPU startup, BLAS-dependent correctness, model inference and performance NOT_RUN |
| Same llama.cpp, Vulkan | Pinned Vulkan backend/build and PCI helper | Phase2 64-element Vulkan CPU fixture PASS; Phase3 CPU GGUF F32/F16/Q4_0/Q5_0/Q8_0 golden completions; Phase8 bounded CPU replay PASS | RADV exact BDF enumeration, GPU offload and per-device utilization NOT_RUN; CPU Vulkan evidence is software execution |
| Native Vega kernels, pinned Noble compiler above | Phase8 FP32/FP16-accumulation GEMM, softmax/RMS, SiLU and INT8 dequantization build/ISA evidence | Offline and CPU orchestration fixtures | Odd-shape GPU comparison, library integration, measured occupancy/bandwidth and thermal behavior NOT_RUN |
| ComfyUI `0.47.0`, `46cae1dcdc9aa948ab48af9a894005fb48956f70`;80-wheel environment lock | Pinned source, licenses and headless dependency profile; real historical68-package headless stage; preserved overlay snapshot | Phase8 CPU loopback API EmptyImage→SaveImage PASS, all4,096 RGB pixels checked | Weight-free workflow is not learned image synthesis; full profile/staging replay, GPU operators, checkpoint load and image model execution NOT_RUN |
| MiniMax-H3 asset revision `4b53a35191437de05370da548e59aeabe2a5a09a`; ComfyUI pin above; ConvRot `7e28a7e373f1ae3ff2101826ea57225c216ea98c` | Pinned upstream source and license/asset metadata; prepared H3 padding, frame normalization, Snake and ConvRot adapters | Phase8 15 CPU upstream comparisons across5,261 values PASS; no weights | Operator equivalence is not model compatibility. Eligibility review, checkpoints, complete sharding/denoising and video/audio generation BLOCKED/NOT_RUN |
| CogVideoX-2b `1137dacfc2c9c012bed6a0793f4ecf2ca8e7ba01` | Pinned model-card/config/license metadata; selected first FP16 video candidate | No model execution | MI25 operator coverage, offload/host budget, weights and end-to-end video NOT_RUN; upstream NVIDIA memory observations are not MI25 measurements |
| Wan2.1-T2V-1.3B-Diffusers `0fad780a534b6463e45facd96134c9f345acfa5b` | Pinned metadata/config; secondary candidate | No model execution | BF16 default/checkpoint precision requires an admitted FP16 route; weights and video NOT_RUN |
| HunyuanVideo, LTX-Video, other pinned media candidates | Existing source/operator/budget review only; LTX custom license assessed per checkpoint | Generic CPU operators are not model runs | No family-wide compatibility or license claim; full workflows NOT_RUN |
| Windows D3D12/DirectML; isolated DirectML `1.15.4` | Native collector and optional runtime locked with hashes | Retained Windows CI software WARP reference scope | Exact live LUID-bound native driver start and hardware addition NOT_RUN |
| Windows ONNX Runtime DirectML `1.22.0`, ONNX `1.18.0` | Pinned CPython3.12 wheel set, 64-element Add model generator, provider-binding collector | Explicit CPU reference/CI evidence only | Current LUID/ordinal binding and actual DirectML provider execution on MI25 NOT_RUN; CPU fallback rejected |

## New Phase10 startup results

The new [HIP deployment report](PHASE10_HIP.md) and
[loader/startup receipt](../benchmarks/phase10/hip-startup.json) supersede the
Phase9 **startup-not-run** state only for the following early process checks.
The matching private application/runtime deployment was moved to a path with
spaces and the original deployment path was absent during the final checks.

| Phase10 check | Actual new result | Limit |
|---|---|---|
| Isolated dependency closure | CLI42, server41 and bench40 parsed dependency edges, all approved private-runtime or explicit system ABI paths | ELF loader resolution; no dependent kernel dispatch |
| Native CLI/server `--version` | PASS, exit0, pinned `7d58ebd`, eager symbol binding | Version path exits before backend initialization; no model, listening server or GPU enumeration |
| Relocated CLI/server launchers | PASS from the moved path with spaces | Current host ABI only; another host requires its own qualification |
| Fresh application archive extraction | PASS with an explicit symlink to separately verified matching runtime; CLI/server native+launcher versions and all loader closures PASS | Reuses existing runtime; no pristine Noble VM or stock Noble ROCm ABI qualification |
| Bench process startup | NOT_RUN; loader closure alone PASS | Pinned upstream initializes backends before parsing its version flag |
| Linked llama code objects |143 recognized native gfx900 HSA images, all ABI4 | Complete recognized linked-library inventory, not complete dependent runtime coverage |
| Explicit runtime device-file inventory |131 files /883 images;856 gfx900 (828ABI4,28ABI2) and27 other architectures; matching BLAS pack655 gfx900 ABI4 images | Other targets and legacy ABI2 remain in the full runtime. This does not establish every inline kernel or numerical dispatch path. |
| GPU correctness, inference and throughput | NOT_RUN | No physical qualification or performance upgrade |

The fresh extraction receipt is [hip-fresh-startup.json](../benchmarks/phase10/hip-fresh-startup.json).
[Host/Noble ABI evidence](../benchmarks/phase10/hip-noble-abi.json) keeps a pristine
Noble VM NOT_RUN: the stock HIP5 SONAME does not substitute for the modern
artifact's required `libamdhip64.so.7`.

The startup process had no access to KFD, primary DRM/render nodes or writable
PCI BARs, and changed no node permissions, groups, drivers or global runtime.
Installed runtime RECORD checks establish consistency with preserved metadata;
original package digests remain separate pinned acquisition evidence. The
application-only export excludes AMD runtime, driver, firmware and weights.
Its content verification and byte reproducibility are artifact evidence,
separate from the startup receipt and from any future hardware result.

## Support status and precision limits

The retained AMD ROCm4.5.2 MI25 end-of-life notice identifies4.5 as the last
officially supported ROCm release. The pinned TheRock source review
`40538993b5132b6a9bf6c395ceba6472fec475e5` records gfx900 build support without
asserting passing sanity/release qualification. These are the existing pinned
source observations in [COMPUTE_BASELINE.md](COMPUTE_BASELINE.md), not a fresh
claim about the newest vendor support policy. The experimental modern runtime
and successful compilation do not restore official product support.

Vega10's prepared path uses FP32 and supported FP16 operations with explicit
FP32 accumulation where required. No native BF16/FP8, matrix-core or accelerated
INT8 dot-product capability is inferred from checkpoint metadata or an API name.
Quantized storage/dequantization tests and a complete model inference remain
separate. Modern Triton/torch.compile compatibility has no passing target result.

## Receipt and pin sources

- [Noble package lock](../rocm/noble-hip-lock.json), [HIP startup](../benchmarks/phase3/noble-hip-startup.json), [hipBLAS startup](../benchmarks/phase3/noble-hipblas-startup.json).
- [TheRock/Torch wheel lock](../rocm/therock-torch-eager-lock.json), [historical eager result](../benchmarks/phase3/therock-torch-eager.json), [Phase9 HIP compilation](../benchmarks/phase9/hip-llama.json), [complete linked-object inventory](../benchmarks/phase9/hip-linked-objects.json), [development experiment](PHASE9_COMPUTE.md).
- [GGUF/quantization lock](../inference/model-lock.json), [Phase8 CPU llama result](../benchmarks/phase8/llama-cpu.json), [native-kernel build](../benchmarks/phase8/kernels-build.json).
- [ComfyUI/source lock](../inference/comfy/upstream-lock.json), [environment lock](../inference/comfy/environment-lock.json), [CPU workflow](../benchmarks/phase8/comfy-cpu.json), [CPU upstream comparisons](../benchmarks/phase8/upstream-operators-cpu.json), [environment archive](../benchmarks/phase8/environment-archive.json).
- [Pinned alternative models](../inference/comfy/video-alternatives-lock.json), [media candidate review](../video-generation/candidates.json), [H3 eligibility and compatibility](MINIMAX_H3_COMPATIBILITY.md).
- [Windows runtime lock](../windows/compute/runtime-lock.json), [ONNX lock](../windows/compute/onnx-lock.json), [native Windows collector boundary](WINDOWS_COMPUTE.md), [Phase10 Windows reconciliation](PHASE10_WINDOWS.md).

All actual target qualification must retain numerical tolerances, full compared
output coverage, dtype/shape, exact device identity, runtime/library versions,
thermal observations and recovery. Four16GiB boards provide distributed memory;
aggregate capacity alone cannot hold an oversized unsharded tensor on one card.
No Stock/Pro/Hybrid/Universal foundation is selected by this table. The Stock
baseline and each original board remain independent commissioning requirements.
