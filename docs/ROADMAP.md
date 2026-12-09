# Current priorities after the Phase 12 operational preview

1. Verify a fresh one-command HIP install with sufficient persistent storage.
2. Independently commission MI25-A/B with their original firmware and forced airflow.
3. Run scalable VRAM, native HIP/BLAS, Vulkan and sustained stock correctness.
4. Qualify transfers/RCCL and one large layer-split model across admitted cards.
5. Add measured model/KV admission and hard host-memory containment for GPU jobs.
6. Compare matched HIP/Vulkan runs with valid time-aligned telemetry; benchmark
   optimization candidates only after correctness and a physical baseline.
7. Admit reversible runtime tuning only after separate board-specific authorization.

## Preserved earlier roadmap

# Phase11 follow-up

The selected ROCm6.4.4/7.2.1 library closures and native rocBLAS kernel inventories
are verified offline. Full-container/runtime startup, physical MI25 dispatch,
PyTorch/ComfyUI execution and performance comparisons remain unqualified.

1. Commission each original-firmware card independently on the ASUS X99-A; record
   the actual CPU, PCIe routing, cooling, connectors, backups and device access.
2. Execute native HIP/Vulkan/BLAS correctness and tiny inference with exact model,
   firmware, compiler, offload and per-device participation evidence.
3. Resolve rootless-container availability on an appropriate isolated host and
   full fork/source/build/license correspondence before broader redistribution.
4. Measure controlled MXFP4/attention/offload/runtime differences and power traces;
   integrate the candidate primitive only after GPU correctness and timing.
5. Qualify two/three-card transfers, host staging, RCCL and model placement.
6. Preserve unknown PHY bit15, display routing, SMU admission and authentication
   constraints until independent evidence establishes their semantics.

The previous Phase10 roadmap is preserved below.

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
