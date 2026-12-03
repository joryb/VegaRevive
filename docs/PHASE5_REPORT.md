# Phase 5A engineering report

Phase 5 began from verified Phase 4 commit
`3c24dda33349afa41c1820fc7e87a812ed1d40fc`. Local and origin Phase 4
matched, the checkout was clean, and main remained at
`935c0f7802fa64fae3831164e547fb719a65e561`. The baseline suite ran
101 tests with one explicit optional Torch skip.

Implemented source-bound research profiles, dependency and revision
checks, deterministic manifests, reversible mutation verification,
optimization evidence scoring, PCI resource readiness, ordered research
qualification, fixed workload manifests and read-only dashboard research
views. Existing parser reports and runtime interfaces are preserved.

Supported PowerPlay proposals continue through the existing editor.
Manifest verification reruns the complete proposal and rejects tampering.
The CPU-only optimizer replay rejects malformed telemetry, faults,
restoration failures, scope mismatch and policy violations. The shared
dashboard displays the evidence scope, active profile UNKNOWN, pending
recovery and qualification gates. Simulation remains explicitly labeled.

Original Phase 1–4 unknowns remain open where physical evidence is absent.
These include UMC PHY bit meaning, ROM SMC-table consumption, actual SMU
admission, display routing and donor hardware compatibility. Phase 5 adds
no hardware-safe operating ranges. Clock, memory, voltage and fan runtime
writes remain outside physical admission.

The remaining engineering queue includes timed bandwidth collectors,
device-to-device and RCCL correctness, complete image/video model
qualification, sustained thermal runs, trusted firmware integrity coverage,
physical profile admission and dashboard job management. Phase 6 should
prioritize the Stock board baseline, signed Windows candidate discovery,
native numerical collectors and measured workload bottlenecks.

[Profiles](OPTIMIZATION_PROFILES.md) · [Mutation/dependency tooling](FIRMWARE_OPTIMIZATION.md) · [Qualification](HARDWARE_QUALIFICATION.md) · [Status](../benchmarks/phase5/STATUS.json)

The final review repaired incomplete transitive dependency expansion,
missing unknown-byte coverage, malformed qualification bindings and
malformed optimizer limits. Regression tests cover cycles, resealed
manifest tampering, changed preimages, ambiguous hardware IDs and false
qualification labels. The task ledger records all 14 Phase 5A sections
and 21 Phase 5B sections with actual source and test references.
[Persistent task ledger](phase5-tasks.json)

No additional undocumented firmware bit meaning has been established in
this session. Existing decoded field offsets are reused and the four
Phase 2 reports reproduced exactly. The new graph makes existing known
and unknown field evidence accessible without changing their wire layout.

Final local verification ran 119 tests with one optional Torch-environment
skip. All executed tests passed. The separate Phase 5B suite ran 18 tests
and passed the synthetic PowerShell CIM check. The four Phase 2 analysis
reports reproduced byte for byte. Clean-checkout and GitHub execution are
recorded separately when complete.
[Verification evidence](../benchmarks/phase5/verification.json) · [Field graph summary](../benchmarks/phase5/graph-summary.json)

The `835d798` follow-up passed Linux and Windows CI. Its experimental
source-tooling SDK packaged, verified and staged successfully with 200
members. Staged Windows inspector, dashboard and qualification imports
passed. Runtime components remain separate pinned acquisitions. Proprietary
ROM/driver binaries and physical backups are excluded.
[SDK evidence and local artifact](../benchmarks/phase5/sdk-tooling.json)
