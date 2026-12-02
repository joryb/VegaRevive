# Benchmark protocol

`python3 -m benchmarks.run_gfx900` compiles the pinned-in-tree smoke
source, binds the selected HIP index to BDF and records a warmup, repeated
correctness checks and before/after telemetry. Host elapsed time includes
process and transfer overhead. It is not a GPU compute throughput metric.

Keep benchmark inputs, software, model hashes, topology, temperatures,
power sampling scope and warmup fixed when comparing firmware. Record
correctness before comparing latency, energy, throughput or performance
per watt. FP32/FP16 GEMM, INT4/INT8 matrix operations, VRAM and PCIe
bandwidth, peer copies, LLM, image/video and sustained workloads remain
unmeasured. Use the status registry and hardware queue.
