# Roadmap

Phase10 implemented isolated native decompilation, portable HIP loader/version
startup and whole-fleet three-card admission. SDK0.10.0-dev remains experimental.
See PHASE10_REPORT.md and phase10-tasks.json for evidence and unresolved research.

Next executable engineering work:

1. Run the matching HIP deployment in an independently provisioned Ubuntu24.04
   environment and verify the complete system ABI/licensing dependency closure.
2. Establish SMU9 executable architecture/load mapping and trace actual ROM3.1
   consumption; preserve unresolved PHY bit15 and authentication boundaries.
3. Execute the attended original-firmware commissioning procedure on each card.
4. Measure native HIP/Vulkan correctness, selected BLAS kernels and tiny inference;
   then qualify three-card topology, transfers, RCCL and distributed workloads.
5. Test native-ID signed Windows candidates against observed revisions and fresh
   target signature policy; separately collect Mini DisplayPort/EDID/link evidence.

The ordered physical program remains:

1. Reproduce the running target inventory and board cooling with stock.
2. Capture the verified original per-board firmware and qualify recovery.
3. Validate native gfx900 HIP and Vulkan independently with fixed numbers.
4. Measure stock clock/power behavior and run reversible runtime trials.
5. Validate Pro and Hybrid modules one at a time with recovery readiness.
6. Establish reproducible AI workloads, sustained measurements and
   multi-GPU behavior before choosing a release foundation.
