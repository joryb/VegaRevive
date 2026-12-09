# Phase 12 — PARTIAL operational preview

Implemented: operator CLI and user-prefix installation, pinned runtime acquisition
integration, matched Vulkan build, scalable native VRAM tester, actual PCIe
reporting, corrected energy accounting, guarded RAM PowerPlay previews and HP ROM
quarantine. Physical gfx902 Vulkan dispatch and tiny-model inference passed;
native HIP microkernels also passed on gfx902 through an unprivileged Docker diagnostic. Physical MI25 execution remains NOT_RUN; the published gfx900 HIP llama build crashed on gfx902 after enumeration.
See [the concise engineering report](docs/PHASE12.md) for commands and evidence.

## Preserved Phase 11 progress

# Current development status — Phase11

SDK0.11.0-dev is experimental. Phase11 is PARTIAL overall: community source,
compile/CPU primitive checks, firmware comparison, selected runtime architecture
and passive dependency checks are implemented; physical correctness/performance,
full-container startup and complete third-party source/license clearance remain.
Final local verification passed413 tests with13 explicit skips; all101 Phase11
tests passed. Clean SDK replay and hosted Linux/Windows/catalog checks passed for
implementation commit cfd265d. Receipts under benchmarks/phase11 bind the exact
archive, logs and tested source.

See [the Phase11 report](docs/PHASE11_REPORT.md) and
[task ledger](docs/phase11-tasks.json) for current evidence. Main intentionally
preserves Phase2; development continues on phase-11 without merging main.

The entries below preserve historical findings and limitations as recorded at
each phase. They are not a current statement that later tooling is absent.

# VegaRevive progress

| Phase | Status | Evidence or gate |
| --- | --- | --- |
| 1. Initial firmware toolkit and report | PASS | Both ROMs parsed and compared. Bounds, field offsets, extraction, integrity and reversible dry-run covered by tests. Scope and partial decoders documented in the report. |
| 1. Vendor or per-board original MI25 ROM verification | BLOCKED | Community reference available. Physical chip reads and manufacturer provenance are pending. |
| 2. Stock compute compatibility | BLOCKED | Sources pinned for HIP and Vulkan candidates. Host lacks MI25, `hipcc` and `glslc`. No validated installation manifest. |
| 3. Single GPU validation | BLOCKED | Needs physical board, verified stock image and safe cooling. |
| 4. Multi-GPU validation | BLOCKED | Needs physical MI25 pair and recorded PCIe topology. |
| 5. Firmware optimization | BLOCKED | No measured stock baseline, per-board backup or verified mutation policy. |
| 6. AI and video optimization | NOT_TESTED | Candidate selection and benchmark protocol only. |
| 7. Installer and dashboard | NOT_TESTED | Diagnostic/preflight entry points exist. Dependency provisioning, authenticated actions, telemetry UI and releases are pending. |

The first comparison was corrected after a regression test caught one PHY-table
byte difference that field-level inspection missed. Another check against
the pinned driver corrected the GFXCLK revision-1 record stride before
publishing the final reports. Firmware parsing and software compatibility
are separate workstreams. Current benchmark evidence is recorded in
`benchmarks/STATUS.json`.

Decision: preserve stock board firmware for the first single-GPU run.
The WX cross-flash would change provisions unrelated to the initial compute
test and has no demonstrated benefit. Test runtime power control against
each board's reported limits before considering a permanent experiment.
All five user power targets (150, 175, 200, 250 and 300 W) are NOT_TESTED.

## Phase 2

Phase 1 baseline and byte-replay PASS. Phase 2 adds logical Stock / Pro /
Hybrid plans, GfxInfo and display records, PowerPlay field previews,
live read-only capability inventory, transient runtime cap trials and
journal recovery, a loopback viewer, offline stability/profile/AutoTune
evidence gates and a per-GPU placement planner. Physical trial and
benchmark execution is BLOCKED. Both candidates remain eligible for
hardware evaluation and no firmware production foundation is selected.

Phase 2 verification completed with 33 tests passing and byte-identical
replays of both ROM reports, their comparison and the GOP report. The
Vulkan CPU fixture checked 64 values. The isolated pinned llama.cpp Vulkan
build produced `llama-cli`, `llama-server` and `llama-bench`, and each
passed a startup check. The initial SPIRV-Headers configure failure is
retained with the corrected build log. These are development-host checks.
No MI25 clocks, power, performance, output, reset or multi-GPU results
were measured. See `benchmarks/phase2/STATUS.json`.

## Phase 3 development

Verified the Phase 2 reference at `935c0f7802fa64fae3831164e547fb719a65e561`.
The [coverage matrix](docs/phase2-coverage.json) records the original
scope and the physical admission defect. The [task ledger](docs/phase3-tasks.json)
tracks the implementation and evidence for this branch.

The [SMC decoder](docs/SMC_DPM.md) maps 422 PowerPlay fields and 40
watermark fields in the MI25 reference. The ABI probe passed. The
independent UPP decoder agrees on 572 shared nonreserved fields across
the two images. The offline editor verifies the exact reversible diff
and reports legacy checksum compensation. The firmware graph combines
553 function and command records. Its display trace identifies the
WX9100 GOP installation call and the unchanged PCI ID mismatch with the
MI25 reference. The SMC table consumer, physical PHY meaning and MiniDP
routing are still open.

The isolated HIP candidate built and started with a native gfx900
code object. The staged rocBLAS package supplied two gfx900 objects.
The CPU llama.cpp inference harness verified two completions per
checked precision. The registered Vulkan CPU workload verified 64
output values. See the [compute evidence](docs/COMPUTE_COMPATIBILITY.md)
for versions, scope and reproduction.

Hardware admission is bound to a root-owned policy digest and live
VBIOS. AutoTune and cooling tests use synthetic devices. The local
hardware runner records baseline evidence independently of write
authorization. The development host does not enumerate an MI25.
Stock numerical verification, Pro display compatibility, Hybrid
integration, physical cooling, and one-to-four GPU scaling remain
pending.

### Phase 3 compute and display follow-up

The Noble hipBLAS configuration compiled and passed its host startup
probe. An independent TheRock eager candidate started from isolated
PyTorch/ROCm wheels and checked five CPU numerical cases. The Torch,
BLAS, FFT, RNG, and RCCL archives each yielded a native gfx900 sample.
The video fixture compared 5,088 NumPy outputs against scalar references.
Device execution remains gated by stock hardware and render access.
[Compute evidence](docs/COMPUTE_COMPATIBILITY.md)

The GOP follow-up recovered the DriverBinding callbacks and the ordinary
display-device-mask gate. It also bound the EDID fetch to the hardware
I²C and DisplayPort AUX ATOM slots, whose command bytes match across both
ROM references. Actual D05133 display routing and link behavior, and the
separate UMC PHY bit, remain unresolved. [Firmware evidence](docs/FIRMWARE_ANALYSIS.md)

## Phase 5A and Phase 5B

Reconciled the clean Phase 4 checkout with GitHub and the original main
reference before creating phase-5. The baseline verification ran 101
tests with one explicit optional-environment skip.

Added source-bound research profiles, deterministic reversible manifest
verification, dependency and revision checking, Universal lane planning,
recorded optimization evaluation, multi-card platform readiness and
qualification queues. The dashboard exposes read-only research history,
firmware branches, qualification, optimization and imported Windows data.

Inspected original AMD PRO 26.Q1 pre-RDNA and Microsoft Azure MI25 MR5
packages. The observed matching IDs are 6861 REV_00 and 686C REV_00
respectively. Neither inspected set names native 6860. Bare-metal Windows
initialization and any minimum firmware solution remain unknown.

PowerShell syntax and synthetic CIM diagnostics passed locally. Physical
Windows and Linux GPU operation, measured workload optimization and
cross-platform profile qualification remain BLOCKED or NOT_RUN. See the
Phase 5 reports for actual scope and remaining Phase 1–5 work.

Phase 5 review fixed transitive dependency expansion and unknown-byte
coverage, malformed qualification and optimizer records, repeated PCI ID
components and a Windows dashboard import dependency. Added an explicit
OpenCL device-bound numerical probe. Host enumeration returned zero
OpenCL devices, so numerical execution is BLOCKED. The persistent Phase 5
ledger retains partial offline tasks and physical blockers separately.

The phase-5 branch was pushed at `1a11645`; its first Linux and Windows
GitHub jobs passed and a fresh clone passed with 22 environment/input
skips. The follow-up checks unmatched Windows PCI functions, requires
actual dxdiag XML, reparses Universal source reports against their bytes,
and packages the Windows tools in SDK `0.5.0-dev`. Final local verification
ran 119 tests with one optional Torch skip and 18 Phase 5B tests; all
executed checks passed, including both synthetic PowerShell cases.

## Phase 6 — collectors and attended Stock qualification

Continued from `5fcbb89efebe6d8a0135da4f6076c148c17dc154` on the dedicated
`phase-6` branch. Main remains unchanged. Original historical AMD packages
were acquired and hash-bound outside Git; active INF model matching is now
separated from product-label strings. PRO Server 17.Q4 provides a native
6860 REV01 rule, and the original catalog/INF passed hosted Windows signing
verification. No physical driver was installed.

Native HIP transfer, RCCL and sustained GEMM collectors built in isolated
Noble/TheRock environments. Windows DXGI, D3D12 and DirectML compiled and
ran explicitly labeled WARP numerical references. Actual MI25 execution is
blocked pending workstation assembly and per-card qualification. Thermal
supervision has an independent process watchdog and sensor-heartbeat lease;
missing monitoring or faults stop owned workloads. The Stock runner retains
separate MI25-A/B identities and backups. It authorizes no firmware writes.

CPU streaming LLM output and chunked attention/causal Conv3D correctness
were exercised. Model acquisition remains bounded; no large model weights
were downloaded. The dashboard adds bounded telemetry history, queue status
and authenticated cancellation; physical job dispatch remains an attended
CLI operation. SDK packaging advances to 0.6.0-dev. Full Phase 6 coverage,
results and remaining offline engineering are recorded in the Phase 6 report
and task ledger; this phase remains PARTIAL.

Phase 6 source verification at `babbd2d` passed 167 local tests (5 optional
Torch skips), 18 Phase 5B tests, and the overlapping 48-test Phase 6 subset
(4 optional Torch skips). Staged SDK verification passed 167 tests with 26
explicit ROM/optional-environment skips. Linux and Windows CI run 47296761048
passed, including isolated ONNX CPU provider execution. The experimental
SDK archive and complete provenance are recorded in benchmarks/phase6/sdk.json.
Packaging verification repaired omitted test and knowledge-graph inputs;
raw ROM images and proprietary driver packages remain excluded.

## Phase 7 and 7B

Continued from3632b392f2950fb003d2077e238ee26504ac443c on phase-7 after a clean
remote reconciliation and passing Phase6 baseline. Added runtime/capability
selection, journaled isolated environments, eight-device offline planning,
commissioning integration, allocated-buffer VRAM tests and optional ComfyUI
source/workflow/model tooling. Repaired detached nested HIP supervision.
A real Vulkan SDK generation and pinned ComfyUI source archive were staged
outside Git. The CPU LLM configuration and generic INT8 dequantization references
passed. Physical GPU qualification, native H3 execution and full model sharding
remain unqualified. Final evidence and the persistent phase7 ledger distinguish
all static, build, synthetic and CPU results from physical results.

Phase 7 final implementation source ca91d50 passed Linux and Windows CI. Local
verification ran 198 tests with 7 optional Torch skips; the staged SDK ran 198
with 28 explicit local-firmware/environment skips. Supplemental Torch execution
passed 19 CPU references. The final SDK package is byte-reproducible and its
native VRAM collector/build hashes are included for commissioning without
recompilation. Real isolated installation, relocated CPU execution, verification,
rollback and managed removal passed. Runtime caches are preserved and reported.
Physical MI25 execution and complete MiniMax H3 generation remain NOT_RUN/BLOCKED.
See benchmarks/phase7/ and docs/PHASE7_REPORT.md for evidence and remaining work.

## Phase 8

Started from verified Phase7/origin07a68c6; previous branches and main retained.
Pushed per-device DRM/KFD admission repair9d78867 and native gfx900 primitives,
memory planning and tensor execution d35fd71. Pushed pinned optional ComfyUI,
explicit H3/ConvRot operators and Vulkan split options1018648. Windows CI exposed
a POSIX-only import in the portable LLM path; f289bdc repaired it without
bypassing HIP workspace locking and subsequently passed Linux/Windows CI.

The real headless ComfyUI CPU workflow checked all4096 output pixels. Fifteen
CPU comparisons with pinned upstream functions checked5261 generated values.
The expanded native kernel collector compiled and ISA inspection confirmed
gfx900 packed FP16, FP32 arithmetic and LDS use. CPU fixtures validate pipeline
and row partition orchestration, per-card memory rejection and failure cleanup.
Scoped model-component timing hooks were added to the existing qualification
runner. Complete model generation, HIP llama, async/P2P integration and physical
multi-card execution remain unfinished; no synthetic evidence is certification.

SDK0.8.0-dev packaging and final verification receipts are under benchmarks/phase8.
See docs/PHASE8_REPORT.md, docs/phase8-tasks.json and docs/PHASE8_QA.md for actual
results, reproduction commands and explicit remaining offline/hardware work.
No board firmware, power settings, system drivers or production services changed.

Final code9f960527f27056e1bdb61cd12953fca3cdd868ac passed Linux and Windows CI
run47451197150. Local verification ran221 tests with12 optional Torch skips;
the isolated CPU operator suite ran18 with no skips. The staged SDK ran221
with33 explicit environment/local-ROM skips. Full SDK byte reproduction passed,
as did relocated golden-token CPU inference after the relative-path repair.
The0.8.0-dev archive digest and source binding are in benchmarks/phase8/sdk.json.
The tested headless environment was byte-verified into a local compressed archive
before its task-created unpacked files were removed to restore disk headroom.
Only final receipts/documentation follow the packaged code commit.

## Phase9 — hardware and driver engineering

Reconciled local/remote Phase8 at0785822 and reverified the original0.8 SDK
digest. New branch phase-9 preserves main and all prior evidence. Pushed917bc7d
(SMU inventory/consumer analysis),8db7d8f(display dependencies),48ad760(offline
tuning/feature planning),18d09f7(Windows qualification). No physical operation.

Added96 SMU command declarations,32 feature bits,62 literal selected call sites,
three AVFS transfer formats and26 exact ROM-to-driver fields per reference.
CPU-compiled source checks cover96IDs,32masks,265VID conversions and3layouts.
Display analysis separates9WXpaths from6Linux connector candidates; the MI25
reference has0paths and an8-byte table.40-byte table-only candidates remain
BLOCKED. Matching logical GPIO definitions do not establish physical routing.
Windows tooling resolves Models-section precedence, exact device instances and
SetupAPI transactions; native-ID PRO17.Q4 remains physically unqualified.

Local source suite270tests,12optionalTorch skips; isolated CPU supplement18tests,
zero skips. New Phase9 suite49tests,zero local skips. Full inherited verification
and synthetic PowerShell collector smoke passed. Physical GPU execution,
display output, Windows driver initialization and tuning remain NOT_RUN.

Read-only inspection later confirmed /srv/host on a separate filesystem with
13GB free; VegaRevive performed no mount/partition changes. Acquired/hash-locked
the matching611MB TheRock development wheel, streamed its3GB nested archive
into a new external development tree and preserved the prior runtime base.
Modern HIP llama configures natively for gfx900 after explicit device-library
paths; compilation is tracked separately in the Phase9 compute receipt.
See docs/PHASE9_REPORT.md, docs/phase9-tasks.json and docs/PHASE9_QA.md.

The native HIP build completed all three requested llama targets. Static linked
inventory checked all143 embedded GPU objects: gfx900 HSA, numeric ABI4. No GPU
startup or execution occurred. The separately packaged MIT build is76,708,478
bytes and requires the preserved matching runtime; it is not a standalone ROCm
distribution. Exact binaries, dependencies and failed/resolved configuration
attempts are recorded in benchmarks/phase9/hip-llama.json and hip-artifacts.json.

Original Enterprise19.Q1.1 added a native6860REV00 candidate, with distinct C/U
Models sections. Both original INF memberships and catalogs passed Windows CI
kernel-policy verification (run47619448624). Signature receipts never grant
hardware authority. Resource/path/reader/extraction defects were repaired;
CI exposed and verified the short-name and LF digest portability fixes.
Linux/Windows verification and separate catalog CI passed atb8cb8ff. The latest
local source suite ran281tests with12optionalTorch skips; Phase9 ran60 tests
with no local skips, and the isolated CPU supplement ran18 with no skips.
Final SDK receipts and final-tree CI remain separately bound to their commits.

The remaining PRO23.Q3.1 lead was acquired from AMD and models-only analyzed: package66d66234d20a6ac211d2652faa8999a93ad505cf45320818a674b392d493f5bd;525active display rows and no examined native6860 revision matches. It is retained as negative metadata evidence, with signatures NOT_RUN. Nine retained package inventories are now ranked. The SDK and separate native HIP archive both reproduced byte for byte; final source-bound receipts follow packaging.

Final packaged source789ef73a7801f9ef9838f92e00bfa46e69e146e8 passed Linux/Windows CI run47654156077 and catalog run47654156117. SDK0.9.0-dev SHA-256479f6a011f1fc0c63b4d75bfa55f4fb0383e62fdf31edc85afabfc911fdfc99e (23,638,493bytes;1024manifest members) reproduced byte for byte. Relocated verification passed281tests with36explicit fixture/environment skips; Phase9subset60with3local-ROM skips. No firmware, driver, tuning, GPU startup or physical benchmark was executed. Final commits after the archived source update receipts only. Independent Blot review and physical qualification remain outstanding.


## Phase10 — native analysis, private HIP deployment and three-card readiness

Started from2e4a2c7187865c76cbecaae0708b0b15e6e00b3d on phase-10. The fresh
Phase9 chain passed281 tests with12 optional isolated-Torch skips. GitHub's
default main remains the Phase2 baseline; later engineering is preserved on
development branches and Phase10 increments are pushed without changing main.

Actual REA6.7.0 CLI and MCP sessions with isolated Ghidra12.1.4 decompiled the
known supplied WX GOP fixture. Complete evidence remains external; selected
assembly, function relationships and hash-bound results are tracked. Existing
Ghidra12.2 and client configuration were not changed. New conditional UMC and
integrity-intersection reports preserve unknown caller state, bit15 semantics,
SMC3.1 consumption and authentication. No firmware or register operation ran.

Native HIP copies now use bounded ORIGIN search strings and private matching
runtime launchers. Nonroot CLI/server versions and loader closures pass after
relocation and fresh extraction with explicit runtime reuse. Full-image
inventory distinguishes143 application gfx900 objects from883 mixed runtime
images (856gfx900). NoGPU bench startup, kernels or model inference executed.
Original3324runtimefiles,13applicationfiles and Phase9archive remain unchanged.

Three-card whole-fleet DC admission, exact monitoring-policy binding, stale
commissioning repair and eight benchmark configurations extend existing tools.
Forty-four new tests cover meaningful changes. SDK0.10.0-dev, final test/CI and
package receipts are indexed in benchmarks/phase10. docs/PHASE10_REPORT.md and
docs/phase10-tasks.json retain unresolved research and hardware requirements.
Physical display, Windows initialization, clock/voltage/power behavior and all
MI25 numerical/stability/performance evidence remain NOT_RUN. No global driver
installation, tuning, firmware flash or physical stress test was performed.


Phase10 delivery: source d02bf116912dbd3a6553b1e128831e7a9c67eafe passed fresh
Linux/Windows CI47811633875 and original catalog CI47811633916. The hosted
UID fixture defect was repaired without weakening private-state admission.
Local325tests:313PASS/12optionalTorchskips; extractedSDK325tests:288PASS/37
optionalTorch/localROMskips; Phase10subset44PASS locally,43PASS/1ROMskip
when packaged. SDK0.10.0-dev SHA75d7345928ede54651f68930a986e9882c291c996e33a2f3440deb081543a708
(23,778,669bytes,1072members) independently reproduced byte for byte. External
SDK and separate relocated HIP artifact paths/digests are in benchmarks/phase10
receipts. Later delivery commits update receipts only. Physical MI25 execution,
Windows start, display, tuning and firmware modifications remain NOT_RUN.
