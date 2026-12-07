# Phase10 engineering report

Phase10 starts from Phase9 commit
`2e4a2c7187865c76cbecaae0708b0b15e6e00b3d` and develops on `phase-10`.
SDK0.10.0-dev remains experimental. Physical commissioning is NOT_RUN.
This is a completed software increment with unresolved firmware research and
hardware qualification, not a declaration that every Phase10 objective is done.
The [persistent ledger](phase10-tasks.json) separates implementation, execution
and blockers. The [evidence index](../benchmarks/phase10/STATUS.json) and linked
receipts preserve exact sources, tool identities, hashes and limitations.

## Repository and baseline

Private GitHub default `main` remains935c0f7, the intended preserved Phase2
baseline. Phase9 contains55 additional commits. Selecting `phase-10` exposes
the inherited Phase3–9 work and new changes. No histories were overwritten,
default branch changed, or main merged. New verified increments are pushed.
Use [reconciliation](PHASE10_RECONCILIATION.md) for source selection/audit scope.

Before modifications, the existing verification chain passed281 tests with12
optional isolated-Torch skips. The final suite, clean extracted SDK replay,
source binding, package digest and CI results are recorded in Phase10 receipts.
Do not add repeated phase-subset counts to the complete-suite count.

## Actual engineering changes

| Workstream | Implemented and observed | Remaining boundary |
|---|---|---|
| REA/Ghidra | Pinned isolated12.1.4 with public REA6.7.0; real CLI entry and MCP Supported decompilation, assembly and relationships | Existing client connection remains12.2; reconnect explicitly or use isolated command |
| Firmware | Exact command12/revision-bound17-record UMC symbolic path and per-table integrity intersections | Caller register block, PHY bit15, signature ranges and direct SMC3.1 consumer unresolved |
| Native HIP | Private matching runtime staging, bounded ELF RUNPATH repair, strict launchers, arbitrary relocation and fresh archive version startup | GPU kernels, full dispatch/model coverage, bench startup and pristine VM NOT_RUN |
| Three-card platform | Installed-fleet DC budgeting, exact thermal policy binding, per-card Stock dependencies, eight benchmark manifests | Actual link widths, electrical envelopes, cooling sufficiency and scaling unmeasured |
| Windows | Reconciled original native6860 REV01/REV00 candidate receipts, existing ordered qualification and numerical collectors retained | No fresh physical driver-start or compute/display evidence; newest viable package unresolved |
| QA/release | Confirmed defects repaired with regression coverage, source-only SDK and Linux/Windows CI integration | Independent external Blot review and hardware certification outstanding |

Changed source modules, tests, reports and evidence are listed in the ledger and
Git commits. Existing implementations are extended, not replaced. No new model
weights, proprietary ROM/driver binaries, original board backups or credentials
are shipped. Restricted local references and earlier REA artifacts are preserved.

## Native runtime compatibility

The pinned llama build contains143 native gfx900 ABI4 code objects. The audited
matching runtime contains883 explicit images,856 gfx900, with mixed architectures
and ABI generations. BLAS KPAK contains655 gfx900 ABI4 images. These are complete
explicit-image observations for the examined files, not proof of JIT, algorithm
selection or numerical correctness. All provenance and limitations are in the
[runtime inventory](../benchmarks/phase10/hip-runtime-objects.json).

All loader edges resolved in the relocated application: bench40, CLI42,
server41, with AMD/BLAS/LLVM confined to the private matching runtime and
explicit system ABI dependencies. Nonroot CLI/server versions and launchers
exit0 in the moved directory and a fresh verified application extraction.
The fresh extraction explicitly reuses the already-staged matching runtime,
avoiding a second4GiB copy. It is not a pristine VM test or self-contained AMD
redistribution. System ABI qualification on the target remains required.

The existing Noble environment supplies HIP5; this candidate requires
`libamdhip64.so.7`, `libhipblas.so.3`, `librocblas.so.5`. Combining the wrong
runtime is rejected, not repaired with global library overrides. `llama-bench`
loads backends before parsing `--version`; only its loader closure was checked.
No model was loaded and no GPU was initialized or benchmarked.

The [compatibility matrix](PHASE10_COMPUTE_COMPATIBILITY.md) distinguishes prior
build/import/CPU fixtures from new startup. Existing HIP/Vulkan, PyTorch,
ComfyUI and video tooling remains available; none is promoted to physically
working MI25 AI inference. No new architecture spoofing or CPU fallback claim
was introduced. The complete build was reused rather than unnecessarily rerun.

## Firmware findings and limits

[Firmware reconstruction](PHASE10_FIRMWARE.md) documents exact source/ROM
bindings. The newly established behavior is a conditional consumer path and
integrity-intersection map; no undocumented hardware field acquired a guessed
meaning. Both checksums are valid in each examined reference. PSP type4 aliases
the legacy ROM. This cannot establish which bytes hardware authenticates.
SMC3.1 consumption, selector0 bit15 and actual SMU admission remain unresolved.

GOP mask gating is reproduced through the operational provider. Assembly retains
an alternate ROM-pointer path the decompiler pruned; it must remain an unknown
runtime branch. No display wiring, link behavior or Windows initialization can
be inferred from decompilation alone. No new firmware patch is admitted for
these unresolved dependencies. Existing reversible previews remain research.

Stock, Pro and Hybrid remain equal evidence-driven research foundations; Universal
retains native-ID compatibility work. No production winner is selected. The
150/175/200/250/300W targets are unapproved arithmetic, not approved electrical
limits or measured board power. No firmware, thermal/current protection, memory
timing, voltage or live performance state was changed.

## Tests, QA and resource limits

The final source suite includes44 new Phase10 tests: REA11, HIP14, platform15,
firmware4. They cover malformed archives/ELFs, typed-evidence rejection, process
cleanup, suffix-shared dynamic strings, ignored/inaccessible GPUs, complete-fleet
power accounting, changed thermal policies, stale boot identity and unknown
authentication. Local ROM cases use the private references; clean CI explicitly
skips them. Optional isolated-Torch tests remain separate environment-dependent
skips. Fresh Windows CI is hosted-runner evidence, not MI25 execution.

[Independent review](PHASE10_QA.md) records confirmed defects, exact commands,
scope limits and Blot handoff. Review included original preservation:3,324
runtime files,13 application files and the original Phase9 archive are unchanged.
The recorded audit found no unresolved literal credential or binary candidate
among new source materials; the ignored restricted ROM remains excluded.

External storage is configurable. This session observed limited disk reserves
and used bounded acquisition,768MiB Ghidra heap, single analysis and runtime
reuse. It did not resize storage, remove unrelated data or modify the host OS.
No large model or unrelated build was downloaded. Full raw outputs stay under
`/srv/host/apps/rea/vegarevive-phase10` and are separate from Git.

## Attended first boot and Phase11

On the assembled target, begin with original firmware and one card:

```sh
python3 -m validation.commission procedure
python3 -m validation.stock discover
python3 -m compute.runtime discover
python3 -m validation.display ACTUAL_PCI_BDF
```

The first three are read-only discovery/procedure commands; the display command
also collects read-only actual-BDF diagnostics. Replace the BDF with an observed
identifier, not another card's saved value. Then follow the exact `stock init`,
`inspect`, `backup`, `pci`, `driver`, `monitoring` and gated `run` sequence in
[PHASE10_PLATFORM.md](PHASE10_PLATFORM.md), with the existing first-boot/CH341A
electrical checks. Independent original SPI reads and reviewed sensor thresholds
are prerequisites, not actions this development session performed.

Prioritize Phase11: independent Ubuntu deployment; attended Stock qualification
per card; actual native HIP/Vulkan/BLAS/PyTorch correctness; tiny inference;
measured transfers/RCCL/three-card behavior; target signed-driver testing and
Mini DisplayPort observations. Continue offline SMU architecture/consumer and
signature-boundary research. Separately authorize reversible runtime trials only
after baseline and reviewed board-specific operating envelopes. No flashing or
production activation is implied by this SDK.


## Delivery receipts

Verified source/SDK commit: d02bf116912dbd3a6553b1e128831e7a9c67eafe.
The final local suite ran325 tests:313 passed,12 optional Torch skips; the
Phase10 subset passed44/44. The extracted redistributable SDK ran325 tests:
288 passed,37 explicit optional-Torch/local-ROM skips; its Phase10 subset
passed43 with1 unavailable-local-ROM skip. Prior subset replay and cached
PowerShell synthetic checks also passed. See benchmarks/phase10/verification.json
and sdk.json; repeated phase-subset counts are not additional distinct tests.

SDK: `/srv/host/apps/rea/vegarevive-phase10/VegaRevive-SDK-0.10.0-dev-d02bf11.tar.gz`,
23,778,669bytes,1072manifest members; SHA-256
`75d7345928ede54651f68930a986e9882c291c996e33a2f3440deb081543a708`.
Independent packaging reproduced every byte; archive integrity and extraction
verification passed. Its source snapshot predates these delivery receipt updates.

HIP application: `/srv/host/apps/rea/vegarevive-phase10/hip/llama-hip-gfx900-relocated-7d58ebd.tar.gz`,
76,784,379bytes; SHA-256
`721afa523f818b307ecbea8200f8db28fc546f1497031e34efb055f9b5890e28`.
The private matching runtime is a separate acquired dependency. External
`/srv/host/apps/rea/vegarevive-phase10/SHA256SUMS` covers both deliverables.

[Linux and Windows compute CI](https://github.com/joryb/VegaRevive/actions/runs/47811633875)
and [original catalog verification](https://github.com/joryb/VegaRevive/actions/runs/47811633916)
PASS at the exact verified source commit. Windows results include native collector
builds, software-adapter/CPU fixtures and catalog checks, not physical MI25 start.
The initial Linux test-UID failure is retained in ci-initial.json with its repair;
no ownership gate was weakened. Final delivery commits change receipts only.

Engineering commits:1153fab (fleet admission),5d08f91 (REA/firmware),8fac095
(HIP deployment),f464f98 (SDK/CI integration),d02bf11 (hosted UID fixture repair).
All are on private phase-10; main remains935c0f7. The remaining SMU consumer,
PHY semantics, authentication and physical hardware tasks remain unresolved.
