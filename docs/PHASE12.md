# Phase 12 — operational preview

Status: **PARTIAL**. Start: `4fad3773bae3d9cc7c74a01a5a8fe238921e8eeb`.
The isolated `phase-12` branch preserves the audit and previous phases. Main and
`audit/carbon` were not rewritten. This is an experimental operator tool, not a
hardware-qualified MI25 release.

## Install and operate

On Ubuntu 24.04, install into a new user-owned prefix. No system driver, kernel,
service, boot parameter or security setting is changed:

```sh
./install.sh --operator-prefix "$HOME/vegarevive-preview"
VR="$HOME/vegarevive-preview/bin/vegarevive"
"$VR" doctor
"$VR" devices
"$VR" install --backend vulkan
"$VR" install --backend hip --cache /srv/vegarevive-cache
```

The Vulkan build needs Git, CMake, a C++ compiler, glslc and Vulkan development
headers. The operator can install Ubuntu's packages, or supply an isolated
prefix through PATH, PKG_CONFIG_PATH and CMAKE_PREFIX_PATH. Builds use one job
and pin llama.cpp to `c08d28d08871715fd68accffaeeb76ddcaede658`.
HIP installation reuses the existing hash-bound OCI acquisition, runtime staging
and ELF relocation tools. It acquires ROCm 7.2.1, native gfx900 rocBLAS data and
RCCL, then compiles the PCI-device enumeration helper. Allow about 11 GiB
free when downloading and installing on the same filesystem. With a complete
cache on a separate filesystem, admission requires 3.75 GiB for installation and
2 GiB free on the cache filesystem. The selected runtime skips the base RCCL
payload removed by the image overlay and retains the gfx900 RCCL provider and
its SMI dependency. The installer can use `--ggml-source` to reuse unmodified
headers from the pinned llama.cpp checkout. Interrupted staging keeps its
evidence and can be retried with the same cache.

A fresh Ubuntu installation from the verified layer cache completed with 2.2 GiB
free on the installation filesystem. The loader resolved the private libraries,
the PCI helper started with GPU visibility disabled, and RCCL reported API
version `22707`. Inspection verified 125 gfx900 objects in the llama.cpp HIP
backend, 99 gfx900 rocBLAS kernel files and one gfx900 RCCL object. The installed
server matched both golden eight-token CPU requests. Cold registry acquisition
and physical MI25 execution remain pending.

Existing audited builds can be installed without rebuilding:

```sh
"$VR" install --backend vulkan --bin-dir /path/to/llama/build/bin
"$VR" install --backend cpu --bin-dir /path/to/llama/build/bin
"$VR" install --backend hip --bin-dir /path/to/llama/application \
  --library-dir /path/to/rocm/lib --library-dir /path/to/rccl \
  --ggml-source /path/to/pinned-c08d28d-llama-source
"$VR" serve --backend cpu --model /srv/models/model.gguf \
  --context 4096 --memory-mib 8192 --host-reserve-mib 2048
"$VR" status
"$VR" stop
```

Registration copies application files and verifies runtime/helper/library/data
hashes. It leaves original research artifacts unchanged. Library directories
must persist. Moving a registered runtime requires re-registration. The endpoint
binds to `127.0.0.1:8080/v1`; its API key is in the private file reported at
startup. Independent `--name`, `--port`, `--devices`, `--context`, `--parallel`,
`--gpu-layers` and `--tensor-split` settings support separate instances.
Layer splitting is the default. Aggregate VRAM is never a contiguous allocation.
CPU execution is explicit. GPU serving requires observed GPU offload, PCI-bound
runtime enumeration and independently completed Stock states/thermal policies:

```sh
"$VR" serve --backend hip --devices 0000:03:00.0,0000:04:00.0 \
  --board-state /srv/evidence/state-MI25-A --board-state /srv/evidence/state-MI25-B \
  --model /srv/models/model.gguf --tensor-split 1,1 --context 8192
"$VR" benchmark --backend hip --devices 0000:03:00.0 \
  --board-state /srv/evidence/state-MI25-A --model /srv/models/model.gguf \
  --suite --batch 2048 --ubatch 512 --depth 0 --repeats 3 \
  --flash-attention off --cache-type-k f16 --cache-type-v f16
```

Use `--backend vulkan` with the same model, devices and settings for the other
run. `--suite` runs PP512, PP2048, TG128 and TG512. `--depth` sets the prefilled
context before each timed segment. `--gpu-layers` and `--tensor-split` control
requested placement. The report preserves the raw rows, every model shard hash,
stock firmware bindings and the observed offload counts. Compare actual placement,
power policy and build provenance before attributing a difference to the backend.
The complete suite passed on the tiny CPU fixture with three repeats per workload.
Physical HIP and Vulkan comparisons remain NOT_RUN.

CPU workloads have an address-space bound. GPU workloads have an independent
sampled RSS watchdog, per-card thermal/fan/fault monitoring and a timeout. RSS
sampling is **not hard cgroup containment**, and KV/activation fit estimation
is incomplete. Start with small attended workloads. Stop requests allow llama
to exit before canceling its still-armed watchdog; failed cleanup is reported.
No arbitrary shell command is exposed by these interfaces.

## Commissioning and memory testing

Use [FIRST_BOOT_RUNBOOK.md](FIRST_BOOT_RUNBOOK.md) for independent board intake,
three matching original full-chip reads, backup/recovery and monitoring evidence.
These real entry points remain available:

```sh
python3 -m validation.commission procedure
python3 -m validation.stock discover
python3 -m compute.runtime discover
python3 -m validation.display ACTUAL_PCI_BDF
"$VR" test --device 0 --board-state /srv/evidence/state-MI25-A \
  --hip-lab /path/to/hip-lab --hip-index 0
"$VR" vram-test --device 0 --coverage 90 \
  --board-state /srv/evidence/state-MI25-A --hip-lab /path/to/hip-lab \
  --hip-index 0 --vram-build /path/to/native-vram-build
```

The native tester queries available VRAM, reserves memory, allocates multiple
regions, and verifies 40 patterns plus inversions on the GPU. Patterns include
walking bits, deterministic pseudorandom data and coprime strides. Mismatches
include virtual addresses. A qualifying result must cover at least about 90%
of available memory; the old 64 MiB result cannot qualify a 16 GiB card.
All exposed RAS/AER counters are logged; changes/disappearance abort a supervised
load. This does not prove every physical HBM cell was reached. MI25 execution
of the new tester remains NOT_RUN.

BAR0, total/visible VRAM, current/maximum links, AER and actual topology are
reported separately. BAR0 must be assigned. A smaller CPU-visible aperture is
not treated as a universal compute failure; large allocations and peer transfers
need actual tests. Card count and x16/x8/x4 arrangements are discovery-based.

## Verified results and audit corrections

- Original baseline: 426 tests, no failures, 33 skips. With local ROM fixtures
  and the real CPU-server and benchmark tests enabled: **450 tests, 436 passed,
  14 skipped**.
  Skips: one optional EFI decompressor, one pinned UPP checkout, twelve isolated
  Torch-dependent tests. All four Phase 2 reports reproduced byte for byte.
- Physical Raven `1002:15dd`, gfx902, `0000:09:00.0`: RADV allocated/read back a
  256-byte buffer and checked all 64 FP32 outputs. A separate tiny-model run
  offloaded **6/6 layers**, and two eight-token requests matched the CPU golden
  sequence exactly. A separate repeat observed positive per-process DRM compute-engine time on the selected PCI device during the requests; duplicate descriptors were not summed. Startup plus requests took 0.78 seconds; exposed edge
  temperature was 65 C before/after. This is **not MI25 qualification**, a useful
  model benchmark, sustained stability or FP16/INT8/MXFP4 kernel certification.
- ROCm 7.2.1 HIP application startup passes from an owned copy. KFD access remains
  denied, so ordinary host HIP execution is BLOCKED. A separate unprivileged Docker diagnostic with explicit device passthrough passed on gfx902: 128 packed-half values, 874 GEMM values, 64 Q4 values and 111 each INT8-dequant/SiLU/softmax/RMS outputs. The compiled gfx902 image contains `v_pk_add_f16`. This is not MI25 validation. The published gfx900 llama HIP application enumerated the Raven device but then exited 139 in a separate bounded trial; its gfx902 inference is not working and the crash cause remains unresolved. RCCL's API reports `22707` after
  adding its matching SMI provider. Its compressed code object is native gfx900;
  collectives are NOT_RUN. The published HIP backend contains 125 explicit
  gfx900 code objects. A GFX902 debugger retry reached its temperature stop
  and ended without a backtrace. The crash cause remains open. The inventory
  now decodes linked compressed CCOB carriers within size bounds and checks
  the exact architecture.
- Blot's short/reused power-window defect is fixed. Windows must match timed
  repetition lengths, must not overlap, and need continuous bracketing power
  samples. Trace/window reuse across compared runs is rejected. Joules use
  trapezoidal integration and completed tokens; missing coverage is unavailable.
  GPU sensor and whole-system wall measurements stay separate. Ordinary upstream
  bench output lacks exact per-repeat power timestamps, so CLI energy is unavailable.
- Retained MXFP4 ncols 3–8 objects confirm 32/48/48/64/64/80 bytes of private
  scratch in the community 6.4.4 build versus zero in 7.2.1. Actual dispatch and
  the causal contribution to reported throughput remain UNKNOWN.
- The retained unpack ELF has **15 versus 17** VALU instructions between load
  completion and store, counting the two selector ORs omitted by Carbon, with
  local registers 9 versus 10. Smaller binary size did not prove faster execution.
  The signed-magnitude candidate was not integrated into default inference.
  Both LLVM 18 and 23 reject the proposed SDWA operands on `v_mad_i32_i24` for
  gfx900; the suggested four-MAD substitution is not a drop-in implementation.
- All three ROM hashes match the audit. VoltageObject_Info regulator IDs are
  26/8/26 for AMD WX/HP WX/MI25. The exact HP digest is quarantined in the catalog,
  composition planner and comparison output. Original bytes are preserved.
  Register electrical semantics and UMC PHY bit semantics remain unproven;
  socket-limit fields are not treated as measured board power.
- RAM PowerPlay capture/inspect/preview uses the existing decoder, exact original
  values, dependency checks, hashes and byte-exact reversal. Physical uploads,
  voltage edits, protection edits and automatic persistent tuning are disabled.

Evidence: [gfx902-hip.json](../benchmarks/operational/gfx902-hip.json),
[gfx902-vulkan.json](../benchmarks/operational/gfx902-vulkan.json),
[rccl721.json](../benchmarks/operational/rccl721.json),
[codegen-review.json](../benchmarks/operational/codegen-review.json).
REA's connected ELF profile lacked its configured provider and supports x86-64,
not these AMDGPU objects. LLVM AMDGPU tooling supplied the static verification;
no REA configuration or unrelated installation was changed.

## Local artifacts, reproducibility and remaining work

On the development host, new artifacts are outside Git under
`/srv/host/apps/rea/vegarevive-phase12-artifacts/`: `llama-vulkan-c08/build/bin`,
`vram-final-build`, `rocm721-runtime`, `rccl721`, `operator`, GPU execution logs,
source/package digests and verification logs. `hip-gfx902-smoke` retains native HIP success and the failed llama attempts; `hip-persistent-install.json` binds the installed private HIP application. The copied ROCm runtime was verified byte for byte before registration; original /tmp inputs were preserved. Original `/tmp` caches remain.
Root initially had 4.3 GiB free; /srv/host had 6.3 GiB. The 13 GiB immutable
/tmp layer cache is reproducible; historical scratch trees mix reproducible
builds with unique research, so their full sizes are not declared reclaimable.
Nothing was deleted, and no production service, driver or security setting changed.

Run `bash scripts/verify.sh` once. To include real CPU inference:

```sh
VEGAREVIVE_TEST_LLAMA_BIN=/path/to/matched/llama/build/bin \
VEGAREVIVE_TEST_MODEL=/path/to/stories260K-f32.gguf bash scripts/verify.sh
```

Remaining: cold HIP acquisition; physical MI25 Stock/VRAM/HIP/Vulkan correctness;
multi-GPU transfers/collectives
and model placement; model/KV-aware admission and hard GPU host-memory containment;
matched representative model benchmarks; measured HIP optimization candidates;
separately authorized runtime tuning. No firmware flashing or live tuning occurred.
