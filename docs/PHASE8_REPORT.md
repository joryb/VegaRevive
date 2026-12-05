# Phase 8 — native compute and hardware readiness

Overall: **PARTIAL**. Physical MI25, model generation and multi-GPU execution
are NOT_RUN. No firmware, voltage, power, driver, kernel or production service
changes were performed. No restricted or large model weights were acquired.

## Reconciliation

Started at clean local/origin `phase-7` commit
`07a68c6f38bcad77af11d8d4fb46c78b119a54be`. Origin/main remains
`935c0f7802fa64fae3831164e547fb719a65e561`.
The original Phase 7 CI run 47345009203 passed both Linux and Windows.
The local Phase 7 verification suite passed before edits and again after the
compute changes, including the existing deterministic firmware reports.

The original SDK 0.7.0-dev archive was independently verified: SHA-256
`3d2f4879f125bb6edecfe9d62aced6e7b29e784039800bbb1b21e2128a6c51ee`,
912 manifest entries, source `ca91d506aaff897c6b4f3053c896dfaec1bb5beb`.
All previous evidence is retained. Hardware labels in imported JSON never
confer production qualification or write authority.

## Mandatory accessibility repair

`control/access.py` binds each canonical BDF to its own PCI DRM child,
DRM class entry, back-pointer, `/sys/dev/char` entry and character-device
major/minor. It verifies effective read/write access, node identity and
permission stability. KFD has a separate character-device/permission check.
No node is opened, mknod-created or exercised during discovery.

Runtime discovery, scheduling, live queue admission, continuous thermal
sampling, Stock driver intake, direct HIP collectors and Torch selection now
use device-specific checks. Vulkan/OpenCL discovery can remain candidates
without KFD when their own render node is accessible; HIP requires both.
Libraries and readable nodes establish candidates, not numerical validation.
DETECTED, ACCESSIBLE, BLOCKED, FAILED and UNSUPPORTED are current observations;
RUNTIME_COMPATIBLE and COMPUTE_VALIDATED remain reserved until appropriate
device-bound evidence exists. No GPU inherits another's validation.

Seven fixtures cover mixed permissions, one through four GPUs, missing KFD,
missing/mismatched/back-pointing nodes, reordered enumeration, stale/duplicate
identities, non-AMD adapters, node replacement and changing permissions.
The pure planner rejects inaccessible/duplicated devices; live execution
resamples identity and permissions.

## Native kernels and execution

`kernels/vega_compute.hpp` adds LDS-tiled FP32 GEMM, FP16-input/FP32-accumulation
GEMM, row softmax/RMS normalization, SiLU and signed INT8 row-scale
dequantization. Odd matrix dimensions are included in the on-card numerical
harness. Existing packed FP16 add and Q4 unpack remain intact.
The executable compiled with the pinned isolated Noble clang17/HIP lab.
ISA inspection found `v_pk_add_f16`, `v_fma_f32`, FP16 conversions and LDS
instructions. See `benchmarks/phase8/kernels-build.json` for source/artifact
hashes. GPU correctness, occupancy, bandwidth and speedup are NOT_RUN.
These kernels do not supply matrix cores, native BF16/FP8 or accelerated
INT8 dot products.

`compute/placement.py` budgets persistent weights and KV allocations plus
peak activations, scratch, communications, runtime overhead and safety reserve
per device. It rejects an oversized component even if aggregate VRAM is larger.
The ordered greedy planner accounts for x16/x8/x4 links; it can reject an
otherwise feasible alternative layout and does not estimate measured bandwidth.

`compute/pipeline.py` executes trusted Torch modules and output-row-sharded
linear operations. CPU logical partitions test orchestration without claiming
physical devices. The experimental GPU API requires explicit Stock records,
Torch/thermal baseline, exact HIP-index/BDF binding and a live safety callback;
callers must use the existing attended supervisor. Copies explicitly stage
through host RAM. Async/P2P/RCCL integration, model-specific partitioning and
dashboard launch integration for these APIs remain unfinished. Existing
managed HIP/RCCL collectors and independent workload queues are preserved.

## Isolated ComfyUI and H3

The existing TheRock Torch `2.12.0+rocm10.1.0a20260823` base was reused read-only.
The pinned application source is ComfyUI `0.47.0`, commit
`46cae1dcdc9aa948ab48af9a894005fb48956f70`.
The environment lock records 80 exact wheel URLs, sizes and SHA-256 values,
including matching-date gfx900 TorchVision. The headless API profile installs
68 packages and omits UI/sample-media/docs assets; upstream logs those omissions.
Full profile download is 898,775,098 bytes; headless is 234,143,465 bytes.
The full profile is BLOCKED_STORAGE on this host.

The real headless environment was staged from the resolver's pinned URLs and
moved to `/tmp/vegarevive-phase8-comfy-env` during testing. After numerical
validation, all22,363 files/symlinks were compared with a compressed snapshot
before removing only that task-created unpacked environment. The verified
snapshot is preserved at
`/srv/host/apps/rea/vegarevive-phase8/comfy-environment-snapshot.tar.zst`;
its digest and base dependency are in `environment-archive.json`.
It layers over the pre-existing base and is not a self-contained distribution.
Torch, TorchVision, TorchAudio and NumPy imports passed. TorchAudio's version
differs from Torch; import alone does not establish audio model compatibility.
The automated staging tool separately passed a real synthetic-wheel
stage/byte-integrity/removal test. Replaying its full real lock is NOT_RUN here.
It reserves 1GiB and preserves changed/untracked environments during removal.
Base runtime integrity is separate from overlay integrity.

The CPU API smoke starts an owned loopback server, submits EmptyImage→SaveImage,
checks all 4,096 RGB pixels, saves evidence and terminates the process group.
It is not image generation from a learned model.

The H3 source uses **zero front temporal padding and reflected spatial padding**.
The prior generic replicated-context convolution is retained separately.
New H3 adapters test chunk boundaries and frame-isolated normalization.
The regular H4 ConvRot adapter applies Kronecker factors without a dense
group-size-squared rotation matrix; quantized composition dequantizes to FP32.
Fifteen CPU comparisons against pinned upstream functions passed over 5,261
values, including video VAE, audio Snake and ConvRot groups4/16/64/256.
These independently generated tensors contain no model weights.
Checkpoint loading, model-specific full sharding, mixed-precision denoising,
end-to-end H3 video/audio and deployment eligibility remain BLOCKED/NOT_RUN.

## Alternative video target

Select `zai-org/CogVideoX-2b`, revision
`1137dacfc2c9c012bed6a0793f4ecf2ca8e7ba01`, as the first FP16 validation
candidate. Its pinned model card identifies Apache-2.0 and an FP16 Diffusers
path. Its low-VRAM figures were tested upstream on NVIDIA A100/H100, not MI25.
Offloading/host RAM and operator qualification must be measured on Vega.
[Pinned model card](https://huggingface.co/zai-org/CogVideoX-2b/blob/1137dacfc2c9c012bed6a0793f4ecf2ca8e7ba01/README.md).

Wan2.1-T2V-1.3B is the secondary Apache-2.0 candidate. BF16 default usage and
checkpoint precision must be resolved before a gfx900 FP16 pathway is admitted.
LTX-Video's audited repository still declares a custom license; eligibility
must be assessed per checkpoint. No model-family-wide license assumption is
made. Pinned metadata/config hashes are in `video-alternatives-lock.json`.

## LLM, runtime and Windows limits

Vulkan device selection now supports explicit non-contiguous backend names,
one split weight per BDF and layer splitting. Row/tensor split modes are rejected
on this prepared path. The bounded CPU GGUF fixture reproduced golden tokens
with context512, batch32 and FP32 KV. GPU offload and multi-device utilization
remain NOT_RUN. The managed queue intentionally retains its single-device LLM
gate until device-by-device GPU-use evidence is added.

The matching-date TheRock development wheel is 611,346,229 bytes before
expansion. Acquiring it would violate the workspace disk reserve, so modern
HIP llama configuration remains BLOCKED_STORAGE/MISSING_DEVELOPMENT_PACKAGE.
No newer architecture was spoofed. Modern Triton/torch.compile execution is
unqualified; eager FP32 accumulation remains the prepared alternative.

Existing Windows evidence is retained: PRO17.Q4's original catalog/INF passed
kernel-policy signature and membership checks; it contains a native6860
REV01 rule labelled V320. Physical MI25 revision matching, driver initialization
and Windows11 compute are untested. A new portable import defect was repaired:
POSIX locking is imported only when creating a HIP laboratory workspace and
remains mandatory there. Native DXGI/D3D12/DirectML/WARP/ONNX CI remains separate
from physical AMD execution.

## Verification and remaining work

See `verification.json`, `ci.json`, `sdk.json` and `STATUS.json` under
`benchmarks/phase8/` for final counts, skips, artifact hashes and commit binding.
The independent reproduction sequence is in `PHASE8_QA.md`.

Final source verification ran221 tests with12 optional Torch skips; all12 skipped
CPU operator paths were exercised within the separate18-test isolated Torch
suite, which had no skips. The Phase8 subset ran23 tests with5 Torch skips.
Staged SDK verification ran221 tests with33 skips: the12 optional Torch tests
and21 local ROM/extracted-firmware tests excluded from redistribution.
The native kernel collector compiled; no physical GPU numerical test passed.

Linux and Windows CI passed for final code commit
`9f960527f27056e1bdb61cd12953fca3cdd868ac` in
[run47451197150](https://github.com/joryb/VegaRevive/actions/runs/47451197150).
The final SDK is23,455,321 bytes with956 manifest artifact entries:

`/srv/host/apps/rea/vegarevive-phase8/VegaRevive-SDK-0.8.0-dev-9f960527f270.tar.gz`

SHA-256: `b11719bd6a8423410507e25d82c9750bec778d996a7bdc0e608ea1373c3d05ae`.
A second complete package build on bounded RAM-backed scratch produced the
identical bytes/digest. Relocated CPU inference with `--bin bin/llama`
reproduced golden tokens after repairing caller-relative executable/model paths
before the server changes working directory. The SDK binds the code commit;
subsequent commits contain final receipts and documentation only.

Source commits:9d78867 (access),d35fd71 (native kernels/placement),1018648
(Comfy/H3/LLM),f289bdc (portable imports),e6249b0 (instrumentation/QA),9f96052
(relocated inference/build blockers). No main history was rewritten or merged.

No new firmware fields or SMU/UMC semantics were established in this phase.
Stock/Pro/Hybrid/Universal remain research foundations without a selected winner.
Physical commissioning must use each original board independently.

Remaining work: full ComfyUI deployment replay on adequate storage; native HIP
llama development dependencies; real GPU numerical execution; complete model
loaders/component placement and memory measurements; per-device multi-Vulkan
utilization evidence; async/P2P/RCCL transport integration; authorized H3
eligibility and generation; measured CogVideoX/Wan workflows; Windows native
driver initialization; and single-/multi-GPU thermal qualification.
