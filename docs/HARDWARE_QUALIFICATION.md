# Phase 5 hardware qualification

Run `python3 -m validation.research_queue linux` for the ordered
twelve-stage research queue. The executable first-boot collector remains
`python3 -m validation.qualify`, with existing VR-H01–VR-H07 backup and
recovery identifiers preserved.

The queue requires board, cooling, triple SPI backup, stock boot, PCI
resources, AMDGPU, KFD/Vulkan enumeration, numerical correctness,
sustained stability, admitted runtime trials, multi-GPU tests and
independently authorized firmware evaluation in dependency order.
Each stage declares the observation scope, test procedure, prerequisites
and recovery action.

Records imported with `--records PATH` are operator-supplied evidence.
Each record must include status PASS, the required scope, a board/ROM/device
binding and an evidence SHA-256. Prerequisites must pass with the same
binding. Synthetic records cannot satisfy physical stages. The queue
always reports its final qualification BLOCKED and grants no write
authority. Physical authenticity and completion require the attending
operator and the executable numerical collectors.

`python3 -m validation.readiness` collects per-card PCIe negotiation,
MMIO resources, firmware and memory identity, IOMMU group, NUMA and reset
interface availability. It reports resource overlap candidates.
Above-4G memory addresses are observations. The motherboard firmware
setting remains UNKNOWN, and reset and peer access remain NOT_RUN.

[Existing first-boot commands](HARDWARE_VALIDATION.md) · [Fixed workload manifest](../benchmarks/phase5/fixed-workloads.json)
