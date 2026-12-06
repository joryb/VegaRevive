# Phase9 — firmware, native drivers and hardware control

Baseline: Phase8 final `0785822e3e6fc1c75c5f732aaea0abf8dbbb3581`.
Development branch: `phase-9`. SDK: `0.9.0-dev`, experimental.
Overall: **PARTIAL**. No installed MI25, physical display, driver initialization,
GPU computation, clock/voltage/power experiment or firmware write is claimed.

## Reconciliation and implementation

The actual local tree was clean at the Phase8 final commit. Remote branches
were fetched, main preserved, and the previous Phase8 verification chain passed.
The original0.8 archive was reverified: SHA-256
`b11719bd6a8423410507e25d82c9750bec778d996a7bdc0e608ea1373c3d05ae`.
New work extends existing parsers, branch composition, sysfs observations,
dashboard authentication and SDK packaging. It does not replace them.

The machine-readable acceptance/evidence matrix is
[`phase9-tasks.json`](phase9-tasks.json). Every task separates implementation,
evidence scope, physical status and remaining blockers. Test receipts and
package/build reports belong under `benchmarks/phase9/`. The dedicated QA
handoff is [`PHASE9_QA.md`](PHASE9_QA.md).

## Results against the primary objectives

| Objective | Implemented/static result | Physical status / unresolved issue |
|---|---|---|
| Additional structures | Three SMU9 AVFS transfer layouts:160,388,128 bytes;179 nonreserved fields and4 unknown spans. These are **not asserted to be newly located ROM subtables**. | No captured on-card table; padding preserved and undocumented coefficients remain UNKNOWN. |
| SMU commands |96 source-defined IDs,32 feature bits,62 literal selected driver call sites and2 dynamic/unresolved calls; version-bound offline decoder. | Actual firmware admission and requested/applied effects require the board. Header-only commands remain header-only evidence. |
| Source consumption |26 exact ROM fields per reference joined to driver functions and units; CPU-compiled ABI oracle checks96 IDs,32 masks,265 VID conversions and3 layouts. | Source code expectations are not board-safe limits or observed voltage. |
| Mini DisplayPort blocker | MI25 reference has zero mask and zero paths. WX has9 raw paths but6 Linux connector candidates. Matching HPD/DDC GPIO definitions exist in both. | Physical wiring, harvest status, PHY setup, link training and visible output UNKNOWN. Stock physical ROM may differ from community reference. |
| Display changes | Mask-only is demonstrably incomplete for Linux connector enumeration. Six alternative40-byte table-only proposals include individual donor paths. | Original table has only8 bytes; no safe expansion/relocation or complete GOP/integrity/board dependency proof. No ROM output. |
| Signed Windows candidates | Original PRO Server17.Q4,22.19.640.2, matches6860&REV01. Newly acquired Enterprise19.Q1.1,25.20.15016.9, matches6860&REV00 in two display INFs; both catalog memberships and runner kernel-policy checks PASS. | Exact physical revision, target Win10/11 policy, device start, WDDM, display and compute NOT_RUN. The newest viable native-ID package is not established. |
| Windows restriction | Correct decorated Models selection on synthetic build22631 chooses `ati2mtag_R7500DS`, superseding older `R7500`. Read-only intake and exact SetupAPI parser implemented. | Installation metadata cannot locate a deeper proprietary-driver restriction or certify physical initialization. No firmware identity change is justified. |
| Core clocks | Source supports DPM indexes and legacy OD per-state MHz/VDDC tuples; strict offline preview implemented. | Default pinned Linux policy excludes OD bit14; effective policy, firmware exposure, admitted states and actual clocks unobserved. |
| HBM2 clocks | Source supports memory-state masks and OD MCLK dependency editing, with VDDC/SoC side effects recorded. | Not direct memory-rail control. Complete restoration and safe frequency envelope require each card. |
| Voltage | VDDC lookup/AVFS/OD request paths and inverse VID arithmetic source-supported. Voltage tuple preview preserves expected original values. | No safe board voltage is established. MVDD/VDDCI direct edits, generic VID offsets and continuous curves unresolved/disabled. |
| Power |110/170 socket-limit fields flow into package policy/default limits. `SetPptLimit` is feature-gated. Whole-watt previews enforce observed encoding bounds. | Neither field is measured total-board consumption. SMU setter may return0 without sending; real acceptance and restoration NOT_RUN.150–300W remain research targets. |
| Need for firmware changes | Firmware feature/dependency planner covers Stock, Pro, Hybrid and Universal without constructing ROMs. | No minimal **proven** modification set, no production foundation or winner. Test stock runtime paths first. |
| Runtime paths | Standard AMDGPU state masks, OD tuples, profile, power and exposed PWM paths mapped; read-only capability APIs and authenticated previews implemented. | All Phase9 physical writes disabled, including existing separately admitted power-trial functionality. Windows ADL is only a documented research interface. |
| ROCm | Matching TheRock development package staged separately. Modern HIP llama-cli/bench/server compiled; all143 linked HIP objects target gfx900 HSA. An optional76.7MB own-code artifact is content-verified. | No GPU startup/execution, dependent BLAS correctness or performance claim. Matching external runtime and target relocation still require validation. |
| Multi-GPU | Per-card identity/access regressions preserved; new previews reject duplicates, stale bindings and cross-card requests. | One-to-four physical cards, P2P, RCCL and sustained scaling require independent commissioning. VRAM remains distributed. |

Detailed source URLs, exact offsets, revisions, raw bytes, confidence and consumer
references are retained in `firmware/analysis/phase9/`. The existing422 PowerPlay,
40 watermark and572 shared-field comparison evidence is preserved; no redundant
claim of decoding it anew is made.

## Important source findings and limits

The pinned kernel revision is `adc218676eef25575469234709c2d87185ca223a`.
The selected SMU ABI declares driver interface0xE and PPTABLE version1. The
ordinary mailbox uses MP1 C2PMSG66/82/90. Even query messages require mailbox
writes, so this implementation decodes offline records only. The Linux legacy
`ppfeaturemask` is a separate namespace from the SMU feature bitmap.

SMU transport routines can log a non-OK firmware response and still return0;
some OD validation paths also return0 without completing the intended edit.
Host success or cached readback therefore cannot establish effective settings.
VID conversion runs in the inverse direction: source inputs800 and1200mV map
to VID120 and56. Those reference values are not approved operating voltages.

The MI25-only SMC DPM3.1 table still lacks a proven consumer. The inspected
helper casts a4.1 structure; it must not be applied to3.1. A bounded search
finding no direct selected Vega10 consumer does not exclude SMU boot firmware
consumption. The UMC indirect selector/bit difference remains UNKNOWN and
unchanged. Integrity coverage and safe table relocation remain unresolved.

Connected REA reports its installed Ghidra12.2 as unsupported by the provider
that expects12.1.x. No configuration change or redundant decompilation was
performed. Retained REA exports/evidence were reused alongside pinned source.
See [`PHASE9_DISPLAY.md`](PHASE9_DISPLAY.md) for exact retained evidence IDs.

## Validation and delivery

Local verification ran281 tests with12 optional Torch skips. A separately
isolated CPU supplement ran18 tests with no skips. The Phase9 subset ran60
tests with no local skips. The relocated SDK ran281 tests with36 explicit
local-firmware/environment skips, including60 Phase9 tests with3 local-ROM
skips. The synthetic PowerShell intake smoke passed locally and in Windows CI.
Linux and Windows CI passed on final packaged code789ef73; subsequent receipts
identify the exact archive digest and branch state. The additional catalog job also passed independently.

`benchmarks/phase9/sdk.json` identifies the exact source-bound SDK archive,
SHA-256, byte-identical replay and staging result. `hip-artifacts.json` describes
the separate compiled HIP artifact; its independent replay also reproduced the
same bytes. `verification.json` records test-log digests. All files remain
development artifacts; production installation and physical certification are
blocked. Firmware/driver binaries, original backups and model weights are absent.

All four firmware foundations remain unqualified. Stock provides the required
factory baseline; Pro contains the examined display declarations and GOP;
Hybrid models selective integration; Universal models native-identity OS
compatibility. None has measured advantages. No Phase9 evidence establishes
that a complete cross-flash is necessary for compute, tuning or Windows matching.

Strictly physical work includes actual driver start, connector wiring/link
training, sensors, safe envelopes, applied-value/restoration checks and per-card
compute/thermal/multi-GPU qualification. Further static research remains possible
for SMC3.1 consumption, UMC semantics, protected-region integrity and additional
Windows/OEM releases. The connected REA provider mismatch is an engineering
blocker for new native decompilation, not evidence that these unknowns are
permanently unknowable. Overall Phase9 remains PARTIAL.

## First hardware work and Phase10 sequence

Use [`FIRST_BOOT_RUNBOOK.md`](FIRST_BOOT_RUNBOOK.md) for independently attended
Stock commissioning, [`PHASE9_DISPLAY.md`](PHASE9_DISPLAY.md) for read-only DRM,
EDID and visible-output sequencing, and [`PHASE9_WINDOWS.md`](PHASE9_WINDOWS.md)
for exact revision/candidate/signature/SetupAPI intake. Start with one original
card, forced airflow, three matching SPI reads and verified independent recovery.
No checklist or imported JSON authorizes firmware or tuning writes.

Phase10 should prioritize independent Stock numerical/thermal qualification,
physical Windows revision and signed-driver start, Mini DisplayPort routing and
EDID/link observations, then explicitly authorized reversible runtime trials.
Finish native HIP/RCCL runtime qualification before performance claims, review
the remaining original Windows package leads, restore a compatible REA provider
without modifying protected components, and investigate unresolved SMC/UMC and
integrity behavior. Preserve one Stock reference card. No foundation wins yet.
