# Phase 6 engineering report

Phase 6 remains PARTIAL. Implementation status, execution evidence and
physical certification are separate in [the task ledger](phase6-tasks.json).
Starting commit: `5fcbb89efebe6d8a0135da4f6076c148c17dc154`.
Development branch: `phase-6`; main is not merged or rewritten.

## P0 — native Windows driver evidence

Five additional original AMD historical packages were inspected with
bounded INF/CAT extraction, hash locks and active model-section matching.
See `drivers/windows/historical-lock.json` and `benchmarks/phase6/*.json`.
PRO Server 17.Q4, DriverVer `10/12/2017,22.19.640.2`, contains
`PCI\VEN_1002&DEV_6860&REV_01`, labeled Radeon Pro V320. The other examined
Enterprise18.Q4, consumer20.11.2, PRO24.Q2 and Server2022 PRO24.Q2 packages
contain no active native6860 rule. This does not exhaust every unpublished
or unavailable historical package. Previous PRO26.Q1/AzureMR5 evidence is
reused rather than downloading those packages again.

The original INF membership, catalog signature and SignTool kernel policy
check passed on a hosted Server 2025 runner; Authenticode reported Valid.
The checked catalog, INF and package digests are in `windows-catalog.json`.
REA decoded certificate metadata from the original atikmpag.sys image,
evidence ID `ev_33c38ffdea591de231ba7d07fd3972965aba60a55193774adf760df0f51b7e75`.
REA certificate decoding does not validate trust or explain driver startup.

The candidate requires REV01; the two physical board PCI revisions have not
yet been collected. Catalog trust on a hosted runner proves neither Windows 11
policy admission nor physical MI25 initialization. No INF changes, security
bypasses, driver installations or cross-flashes were performed. Universal
firmware feasibility remains UNKNOWN until the actual blocker is observed.

## P1 — executable collectors

* DXGI adapter LUIDs, device IDs, dedicated VRAM and memory budgets;
  separately checked legacy ordinal mapping for ONNX DirectML.
* D3D12 HLSL and DirectML FP32 addition, all 64 outputs checked after a warmup
  and 3 timed repetitions. Hosted WARP execution is CPU_NUMERICAL_PASS.
* Optional isolated DirectML1.15.4 archive/DLL/license digest verification;
  no global runtime replacement. ONNX environment uses12 exact wheel locks,
  no dependency resolution from floating indexes, and explicit provider checks.
* Native gfx900 HIP pageable/pinned/asynchronous H2D/D2H, device-local copy,
  explicit host staging and peer-enabled transfer routes. Peer admission is
  distinct from proving physical direct PCIe transport.
* Five RCCL operations: all-reduce, all-gather, reduce-scatter, broadcast and
  point-to-point ring. CPU oracle covers1–4 ranks. Library API startup passed;
  physical collectives remain NOT_RUN.
* Timed OpenCL and Vulkan fixed-output probes; unavailable OpenCL device is
  reported explicitly. Vulkan llvmpipe evidence is CPU fixture execution.
* Native gfx900 tiled GEMM stability collector, every output checked,
  progressive 10s through 24h workloads. Compilation/ISA evidence does not
  establish thermal stability, numerical GPU correctness or speedup.

Builds and artifact digests are in `benchmarks/phase6/collector-builds.json`.
TheRock RCCL API startup reported 23007. Wrong HIP SONAME combinations were
rejected rather than masking an ABI mismatch. No upstream compatibility patch
was necessary for these collectors; the patch registry has no invented fixes.

## P2 — independent Stock baseline

`validation.stock` binds serial/manufacturing/PCB observations, three matching
original SPI reads and immutable-by-convention archives separately for MI25-A
and MI25-B. Live PCI/kernel/boot changes invalidate later evidence. Missing
KFD/render permissions, BAR allocation, required temperature/power/tachometer
or kernel fault coverage block load. Thresholds require board-specific review.

`control.thermal` samples exposed readings and supervises owned process groups.
A second process detects supervisor death or a stale heartbeat lease and stops
load. Sensor read completion timestamps are not hardware sample timestamps.
Timeout, cancellation, malformed telemetry, disappearance and failed cleanup
are tested. Operator-supplied JSON is not an independent certification authority.
No record grants hardware-write permission or physical certification.

Exact commands and prerequisites are in [FIRST_BOOT_RUNBOOK.md](FIRST_BOOT_RUNBOOK.md).
Both cards must remain on their original firmware during initial qualification.

## Workload and AI preparation

Managed benchmark jobs use atomic cooperative reservations, bounded resource
budgets and explicit device bindings; real dispatch additionally requires Stock
and thermal admission. Only named HIP transfer/RCCL jobs are currently wired.
External applications that ignore reservations remain outside this coordination.
Dashboard history and jobs are read-only; an owner-only authentication token
option enables cancellation only. Physical web launch is disabled.

The cached tiny GGUF CPU benchmark verifies deterministic streamed tokens,
startup, prompt/generation timings, TTFT and host RSS. GPU energy and rates
remain unmeasured. Layer-memory planning does not implement distributed memory.
Chunked GQA/causal attention and causal Conv3D preserve global boundaries in
CPU Torch tests. BF16/FP8 and silent CPU fallback are rejected.

Image/video qualification collectors verify local snapshot digests, permitted
pipeline metadata, safetensors precision, explicit placement and finite output.
No complete image or video model ran. Non-FP8 LTX 2B distilled monolithic weights
exist in the pinned main LTX repository; a similarly named distilled repository
contains no weights. Conversion to the intended pipeline remains unfinished.
See [MODEL_COMPATIBILITY.md](MODEL_COMPATIBILITY.md) and [VIDEO_GENERATION.md](VIDEO_GENERATION.md).

## Verification and remaining work

Local full suite: 167 tests run, 5 optional Torch skips; no failures.
Separate Phase 5B suite:18 tests pass. Phase 6 subset: 48 run, 4 optional Torch
skips; no failures. The subset overlaps the full suite and is not additive.
Supplemental isolated Torch execution:17 tests,0 skips, CPU_NUMERICAL_PASS.
PowerShell counter fixtures passed. Windows native build and WARP64-output
D3D12/DirectML references passed. A prior Windows workflow failure came from
an expected negative test retaining a nonzero exit code; its harness is fixed.
Both Linux and Windows CI passed at source commit
`babbd2df768eddc78e01f0481d45dcdb271d89aa`, run 47296761048. The Windows
ONNX CPU reference also passed; its retained profiling trace confirms the
requested CPU provider. This establishes no DirectML GPU execution.

Full staged SDK verification passed: 167 tests, 26 explicit skips (21 missing
local ROM/EFI inputs and 5 optional Torch cases). Phase 5B 18 pass, Phase 6
subset 48 with 4 optional Torch skips. Each skipped test and its reason is
recorded in `benchmarks/phase6/verification.json`; counts overlap.
The four local firmware reports remain byte-identical.

The tested SDK archive is
`/srv/host/apps/rea/vegarevive-phase6/vegarevive-sdk-0.6.0-dev-babbd2d.tar.gz`,
23,160,015 bytes,835 members, SHA256
`2b98b55d6cba6ee4491cfa5886dee4f989268b154b06badc589a655edc56b745`.
It includes native kernels and the existing pinned llama.cpp CPU/Vulkan
binaries, source tooling, checked-in text research, tests, locks and notices.
Other compute/model environments still require their isolated staging steps.
Archive verification, relocation and deterministic small-model CPU inference
passed. No GPU certification or public release is implied. Tests found and
fixed omitted SDK test/graph inputs; CI now runs the full suite after staging.
See `benchmarks/phase6/sdk.json` and `ci.json` for exact provenance.

Remaining offline work includes native HIP llama.cpp and device mapping;
a fully locked Diffusers/ComfyUI application environment; distilled checkpoint
conversion; broader custom kernels/torch.compile alternatives; AI-specific
managed jobs and model-sharding execution; Windows Vulkan build integration.
No additional SMU admission, SMC consumption, UMC PHY or display-routing
semantics were established. Unknown firmware bytes remain unchanged.

All physical MI25 numerical, performance, Windows initialization and multi-GPU
results remain BLOCKED/NOT_RUN. Firmware flashing, voltage changes and power
experiments were not performed. Stock, Pro, Hybrid and Universal remain
research alternatives; no winning foundation has been selected.

## Next executable work

Finish native HIP llama.cpp with a native device mapper; lock and stage the
complete minimal Diffusers application environment; validate the selected
non-FP8 LTX distilled checkpoint conversion; expand AI job kinds after their
collectors pass; complete Windows Vulkan build tooling. Continue existing
SMC/SMU and display research without assigning unknown PHY meanings.

Physical work begins with independent board/cooling/power inspection and
three matching original SPI reads for each card, then the attended Stock
runbook. Runtime tuning remains a later separately authorized experiment.
A future Phase 7 should prioritize measured Stock correctness and cooling,
dual-card transfers/RCCL, and only then small GPU LLM/image/video runs.
