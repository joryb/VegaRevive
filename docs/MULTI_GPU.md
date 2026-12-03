# Multi-GPU

The ASRock manual lists PCIE1 and PCIE3 at x16 and PCIE5 at x8 for the
40-lane CPU configuration. PCIE2 is a PCIe 2.0 x4 path and a PCIe M.2
module disables PCIE5. The Xeon E5-2690 v4 exposes up to 40 PCIe lanes.
Physical spacing, BAR allocation, bifurcation support for the installed
UEFI and placement of GT 730 remain validation issues. Four MI25s cannot
be assumed to fit and initialize. Test lane widths under load.

The placement planner accepts independent workloads, per-GPU available
bytes, occupied BDFs and optional NUMA preference. It never double-books
a GPU within its plan. The local reservation CLI serializes cooperative
admissions in a shared per-user directory and blocks already held devices.
External applications are outside this reservation protocol. Process launch
and P2P or RCCL execution remain pending. Aggregate memory requires application-level
distribution. Measure layer sharding and host-mediated copies before
making tensor-parallel assumptions.
[ASRock manual](https://download.asrock.com/Manual/X99%20Extreme43.1.pdf#page=23) · [Intel specifications](https://www.intel.com/content/www/us/en/products/sku/91770/intel-xeon-processor-e52690-v4-35m-cache-2-60-ghz/specifications.html)
The Phase 3 registered job manager runs a local CPU Vulkan correctness
fixture and records its process status, log, timeout and cancellation.
Use `python3 -m control.workloads NEW_OUTPUT_DIRECTORY vulkan-cpu-correctness`
as a regular user with the isolated Vulkan build kit available. The
[CPU execution record](../benchmarks/phase3/workload-manager-vulkan-cpu.json)
contains the 64-element lavapipe check. GPU placements remain cooperative,
and processes started outside VegaRevive are outside those reservations.
