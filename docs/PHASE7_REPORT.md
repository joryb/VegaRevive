# Phase 7 and 7B implementation report

Baseline:3632b392f2950fb003d2077e238ee26504ac443c, clean and equal to origin/phase-6.
Development continues on phase-7; main and previous branches are preserved.
The complete baseline verification passed before edits. Phase6's four firmware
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
  device budgets. Independent queues have configurable concurrency up to8.
  Native multi-device transfer/RCCL collectors retain their four-card limit;
  no transparent unified VRAM or model-sharding execution is advertised.
* Typed LLM configuration supports context, batch, partial GPU layer requests,
  FP16/FP32 KV storage and explicit host KV placement. A named llama-vulkan job
  reuses reservations, exact device selection and thermal supervision. The small
  CPU fixture passed with context512,batch32 and FP32 KV. Native HIP llama,
  large-model qualification and multi-device model execution remain unfinished.
* validation.commission unifies host/runtime/topology observations with verified
  per-board Stock attempts and a prerequisite-ordered18-stage report. It forwards
  existing Stock intake/run commands rather than introducing another evidence
  store. New supervised Stock stages cover allocated-buffer VRAM patterns,
  transfer collectors and small Vulkan LLM correctness.
* hip/vram.cpp compiled for gfx900. Six patterns validate a default64MiB GPU
  allocation against independently computed CPU words. This is not full16GiB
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
were audited. ComfyUI source archive SHA-256 was verified and1379 files were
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
runbook. Phase8 should prioritize measured original-firmware correctness and
cooling, then dual-card transfers/RCCL and small qualified inference workloads.
