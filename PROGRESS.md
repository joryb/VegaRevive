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
