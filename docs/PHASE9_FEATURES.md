# Phase 9 firmware feature dependency planner

`firmware.features` connects desired capabilities to the existing branch catalog,
composition solver and firmware dependency graph. It introduces no second graph
engine and does not construct an image. Stock, Pro, Hybrid and Universal remain
independent candidates. `production_foundation` is always null.

```sh
python3 -m firmware.features matrix
python3 -m firmware.features matrix --rom ORIGINAL_RESEARCH_ROM
python3 -m firmware.features plan FEATURE_SPECIFICATION.json
```

The matrix covers Linux compute, native Windows compatibility, UEFI GOP,
Mini DisplayPort, core/HBM2/SoC clocks, voltage, power cap, cooling and multi-GPU
operation. Every feature declares module dependencies, relevant parsed firmware
structures, driver behavior, version-matched Linux SMU command IDs, hardware
requirements, uncertainty and physical test status. Windows SMU behavior is
explicitly unknown; a Linux ABI declaration is not proprietary-driver evidence.

Feature plans require a source SHA-256, known branch, explicit research board
label, uniquely selected features and optional module-to-donor assignments.
The source and donors are parsed from bytes with the existing ROM parser.
The `base` donor alias is reserved for the exact source and cannot be replaced.
The existing solver checks base PCI identity, verified checksum mechanisms,
coupled donor groups, GOP/image identity and dependency order. The existing
research graph retains unresolved dependencies, revision conflicts and unknown
field ranges. Known parser revisions are taken from its existing fixed layouts
and variable decoders; SMC DPM3.1 points to the separate source-backed decoder.

An exact plan specification has the following fields. The CLI additionally
accepts `source` and `donors` as paths relative to the specification file:

```json
{
  "schema_version": 1,
  "branch": "stock",
  "board": "ACTUAL_BOARD_LABEL_FOR_RESEARCH_ONLY",
  "source": "original-reference.rom",
  "source_sha256": "EXACT_SOURCE_SHA256",
  "features": ["core_clock", "power_cap"],
  "module_donors": {},
  "donors": {}
}
```

Missing or unsupported structures stay unresolved. Selecting a feature is not
permission to transplant a table. `minimum_proven_modifications: []` means no
mutation is established, not that no changes are necessary. No ROM bytes are
emitted. Unknown bytes, HBM2 configuration, identity and electrical protections
are unchanged. Plans bind the source, preserve its digest and receive a
deterministic manifest digest. Caller-supplied qualification/authorization
labels are rejected by the strict schema.

Future experimental image generation still needs the independently verified
physical original, exact board revision and flash capacity, three matching
reads, reviewed dependencies and byte-level reverse diff, integrity review,
preserved protections, independent recovery and separate explicit approval.
None is authorized in Phase9. Runtime interfaces should be qualified before
deciding that firmware modification is needed for tuning.

`tests/test_phase9_features.py` uses a synthetic ROM to exercise all four
foundations, module dependency closure, source binding, unknown-byte preservation,
deterministic results, unsupported revisions, conflicting donors and rejection
of self-qualification. Physical display, driver initialization, SMU acceptance
and firmware compatibility remain NOT_RUN.
