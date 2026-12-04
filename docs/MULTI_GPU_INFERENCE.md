# Multi-GPU inference readiness

One through eight cards can be represented independently by PCI address,
fingerprint, capacity, negotiated PCIe width and NUMA locality. Reported nominal
aggregate capacity is16/32/48/64/96/128GB for1/2/3/4/6/8 cards. It is never a
single allocation. Actual available memory comes from each device independently.

validation.topology.choose accepts explicit include/exclude lists and independent
shard sizes. Unknown P2P is not treated as available. Host-mediated plans require
an explicit staging allocation and sufficient host RAM. Planning tests cover
x16/x8/x4 asymmetry, eight cards, excluded devices and ambiguous identities.

control.engine supports independent HIP/RCCL collector jobs and a single-device
llama-vulkan fixture job. `run --concurrency 8` allows eight independent workers;
its default remains4. Each real card needs its own Stock evidence and monitoring.
Current native multi-device transfer/RCCL probes support at most4 cards. There
is no automatic eight-card collective or tensor-parallel H3 implementation.
Reservations coordinate participating VegaRevive processes only.

inference.models budgets explicit per-layer weights, KV allocations, workspace
and reserves across up to8 devices. It is a planner, not a distributed backend.
H3 estimates additionally describe component/attention residency and host-memory
assumptions. Equal DiT partition and bounded layer streaming are not operational
H3 capabilities. A fitting estimate still returns BLOCKED for execution.

Model tensor/pipeline parallelism, true P2P transport, layer-streaming quality and
scaling remain unqualified. Do not infer performance from link width alone.
