# Phase 7 and 7B implementation report

Baseline: 3632b392f2950fb003d2077e238ee26504ac443c, clean and equal to origin/phase-6.
Development continues on phase-7; main and previous branches are preserved.
The complete baseline verification passed before edits. Phase 6's four firmware
reports and existing research are retained. This is a developer preview, not
production certification. Overall status remains PARTIAL.

## Implemented integration

* compute.runtime assembles read-only Linux runtime/library/package/device
  observations and explicit native DXGI LUID selection on Windows through the
  existing hash-bound collector. PCI IDs infer architecture; runtime architecture
  confirmation remains separate. Experimental selection and CPU fallback require
  explicit flags. Imported status labels never grant production admission.
* sdk.manager adds plan/check/dry-run, isolated SDK/HIP laboratory staging,
  generation journals, integrity verification, rollback, interruption recovery
  and managed-file removal. Existing host packages/drivers are untouched.
  The real Vulkan developer SDK was staged and verified in an external directory.
  Production manifests remain blocked. ComfyUI full dependency staging is partial.
* Existing topology and per-layer memory planners now handle1–8 independent
  device budgets. Independent queues have configurable concurrency up to 8.
  Native multi-device transfer/RCCL collectors retain their four-card limit;
  no transparent unified VRAM or model-sharding execution is advertised.
* Typed LLM configuration supports context, batch, partial GPU layer requests,
  FP16/FP32 KV storage and explicit host KV placement. A named llama-vulkan job
  reuses reservations, exact device selection and thermal supervision. The small
  CPU fixture passed with context 512, batch 32 and FP32 KV. Native HIP llama,
  large-model qualification and multi-device model execution remain unfinished.
* validation.commission unifies host/runtime/topology observations with verified
  per-board Stock attempts and a prerequisite-ordered18-stage report. It forwards
  existing Stock intake/run commands rather than introducing another evidence
  store. New supervised Stock stages cover allocated-buffer VRAM patterns,
  transfer collectors and small Vulkan LLM correctness.
* hip/vram.cpp compiled for gfx900. Six patterns validate a default 64MiB GPU
  allocation against independently computed CPU words. This is not full 16GiB
  HBM coverage; actual device execution is NOT_RUN.
* The dashboard exposes platform/runtime/model/diagnostic/history views and an
  authenticated local selection-preview API. It does not apply that selection,
  launch arbitrary commands, download models or expose firmware writes.
* Named Stock/Efficiency/Balanced/Performance/Custom profile drafts retain
  150/175/200/250/300W as research targets. Missing/ambiguous bounds, power
  increases and lack of administrator admission block activation.

## Confirmed defects repaired

Nested HIP collectors formerly started a new session inside the thermal
watchdog group. They now inherit the owned group when launched by the supervised
queue/commissioning runner, while standalone collector timeout cleanup retains
its independent group. An actual synthetic process-group regression covers both.
Installer inventories retain safe internal library/directory/dangling documentation
symlinks without following them during deletion. Bad paths, malformed state,
modified files and interrupted generations are rejected or preserved.
The commissioning report reads validated Stock evidence pointers correctly;
status-only records never become physical certification.

## Generative AI work

Six pinned GitHub sources and the pinned Comfy-Org/MiniMax-H3 asset inventory
were audited. ComfyUI source archive SHA-256 was verified and 1379 files were
staged without installing dependencies or executing upstream installers.
A preserved MIT UI workflow and Apache native API graph retain joint video
and stereo-audio decode paths. Their licenses and provenance are included.

The community model license excludes US/EU/UK/KR; deployment eligibility needs
operator review or separately obtained rights. The gfx1100 INT8 loader and
CUDA/NCCL two-T4 implementation are not gfx900 backends. No plugin accelerator
or model weight was automatically installed. See MINIMAX_H3_COMPATIBILITY.md.

Generic row-scaled INT8-to-FP32 dequantization has a chunked eager reference;
its CPU numerical comparisons passed. It is not a ConvRot/W6A8/NVFP4 loader.
H3 memory plans include component weights, activation/attention estimates,
reserves, host staging and explicit streaming assumptions. All H3 execution
remains BLOCKED regardless of whether an estimate fits. The observation/media
collector can validate API completion and container decoding, but cannot infer
GPU execution, component timings or model numerical correctness.

## Evidence and unresolved work

Final test, CI and SDK results are recorded in benchmarks/phase7/ after their
actual runs. Test counts overlap inherited suites and are not additive.
The machine-readable task ledger separates implementation from execution.
No physical GPU result, firmware change, power change or performance improvement
is claimed. SMU admission, SMC consumption, UMC PHY and display routing remain
unresolved from prior phases; no unknown firmware byte was modified.

Remaining independent engineering includes full pinned ComfyUI/Diffusers
application environments, an audited H3 quantization/mixed-precision loader,
operator/component instrumentation, source-native HIP llama integration and
real tensor/pipeline sharding. Physical commissioning begins with the Stock
runbook. Phase 8 should prioritize measured original-firmware correctness and
cooling, then dual-card transfers/RCCL and small qualified inference workloads.

## Verified end-of-session evidence

Verified implementation source: ca91d506aaff897c6b4f3053c896dfaec1bb5beb.
Linux and Windows CI passed in run 47343796701. The source suite ran 198 tests:
191 passed and 7 optional Torch tests skipped. The overlapping Phase 7 subset
ran 31 tests, 29 passed and 2 optional Torch skips. Phase 5B 18 and the overlapping
Phase 6 subset 48 (4 optional Torch skips) also passed. Supplemental execution in
the preserved isolated Torch environment passed 19 CPU tests with no skips.
Every skip and its reason is retained in benchmarks/phase7/verification.json.

The staged SDK passed the full198-test suite with 28 explicit skips: 21 missing
local ROM/EFI inputs plus 7 optional Torch checks. The inherited subsets passed
as well. All four original firmware reports reproduced byte for byte; see
firmware-replay.json. No physical-card execution is implied by any of these runs.

The final tested archive is
/srv/host/apps/rea/vegarevive-phase7/VegaRevive-SDK-0.7.0-dev-ca91d50.tar.gz
(23,363,915 bytes,912 managed archive entries), SHA256
3d2f4879f125bb6edecfe9d62aced6e7b29e784039800bbb1b21e2128a6c51ee.
Two independent package runs were byte-identical. It includes prebuilt native
VRAM/kernel and llama.cpp components; other runtime/application environments
remain separate pinned staging work. Firmware binaries, AMD driver archives and
model weights are excluded. No release was published.

A real managed SDK installation, relocated runtime discovery and CPU LLM job,
managed-file verification, rollback and uninstall passed. Seven generated Python
cache files were explicitly reported and preserved. Verification covers managed
bytes and does not certify unknown executable runtime files. This repaired a
regression where ordinary Python imports falsely looked like source corruption.

Windows CI also exposed a vendor setup-helper pipe lifetime issue. The MSVC
bootstrap now captures its environment in an owned temporary UTF16 file, retains
bounded process waits and removes the temporary file without logging its contents.
The actual native Windows build and software-reference tests passed afterward.

The native VRAM collector built and its startup descriptor and gfx900 HSA ELF
were checked; GPU execution is NOT_RUN. The media validator decoded a five-frame
CPU FFmpeg fixture with stereo silence. That fixture is not AI video or H3 output.
The upstream review establishes pinned provenance, licensing and selected
architecture/interfaces; it is not a comprehensive security certification.

Original Stock-card commissioning can begin using the prepared runner when the
workstation is ready. Full H3 inference, complete application dependency staging,
model-specific quantization/precision adaptation, component instrumentation and
operational model sharding still require substantial independent engineering.
They are not being mislabeled as hardware-only blockers or completed features.
