# Changelog

## Phase 3

- Reconstructed the MI25 SMC DPM 3.1 candidates and verified their sizes
  and offsets against pinned SMU9 definitions. Added independent UPP
  comparisons and dependency-aware, reversible PowerPlay manifests.
- Built a firmware call graph from REA and added offline GOP and
  Stock, Pro and Hybrid donor validation.
- Staged native gfx900 HIP and rocBLAS correctness probes in an
  isolated Ubuntu build. Added pinned llama.cpp CPU reference
  completions and a PCI-bound Vulkan check for the target.
- Hardened hardware admission and recovery. Added a synthetic tuning
  and cooling supervisor, a local authenticated simulation API, and a
  registered CPU workload runner.
- Added a resumable hardware validation queue, phase coverage ledgers
  and clean-clone CI.

## Phase 2

- Recorded the passing Phase 1 baseline and preserved Phase 1 artifacts.
- Added logical Stock, Pro and Hybrid plans, GfxInfo/display/UEFI-GOP
  evidence, and reversible offline PowerPlay previews.
- Added sysfs inventory, a guarded lower-cap transaction and recovery,
  read-only loopback telemetry, stability assessment, profile admission,
  offline AutoTune ranking, cooling advisories and placement planning.
- Added pinned isolated tooling for the Vulkan build, compile-only gfx900
  verification and a repeated native HIP correctness collector.
- Extended SPI backup intake with optional exact model and capacity metadata.
