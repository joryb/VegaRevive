# Benchmark evidence

Start with the correctness gate in `hip/run-smoke.sh`. It compiles for gfx900,
checks the architecture reported by the runtime and verifies the GPU output
against CPU arithmetic. The smoke test produces a correctness result.

Each subsequent run should record the board label, stock VBIOS digest,
software hashes, kernel, PCIe link after load, NUMA affinity, exact workload
including model digest and precision, elapsed time, and outcome. Record
per-card peak VRAM, sensor names, sampling interval, and the source of power
data. Integrate measured power over elapsed time for energy and state the
missing intervals. Report wall-meter measurements separately from card sensors.

Repeat warm runs under fixed scheduling with one versus two GPUs before
testing three or four. Keep software, inputs, topology and cooling unchanged
for stock versus modified firmware comparisons. Record independent runs and
failures for 30 minutes, 2 hours, 8 hours and 24 hours. Classify unavailable
measurements as BLOCKED or NOT_TESTED.
