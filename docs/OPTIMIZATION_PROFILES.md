# Optimization research profiles

| Profile | Intended investigation | Current qualification |
| --- | --- | --- |
| STOCK | Exact original baseline | BLOCKED pending physical original |
| COMPUTE-ECO | Sustained inference efficiency | BLOCKED |
| COMPUTE-BALANCED | Sustained throughput and thermals | BLOCKED |
| COMPUTE-PERFORMANCE | Throughput within independent operating limits | BLOCKED |
| COMPUTE-HEADLESS | Display inactivity and initialization dependencies | BLOCKED |
| COMPUTE-MULTI-GPU | Resource allocation and concurrent compute | BLOCKED |

With no explicit edit request, every profile retains the original bytes.
The purpose of the profile never supplies an assumed clock, voltage or
power setting. A request must identify exact source bytes and a supported
field encoding. STOCK rejects changes. Profiles include board restrictions,
dependencies, known risks, hardware tests and reversal instructions.

`python3 -m control.evaluate FIXTURE --objective efficiency` evaluates
recorded trials for throughput, efficiency, minimum power, stability or
balanced performance. It requires repeated finite throughput, clock,
temperature and power telemetry, numerical correctness, restoration,
matching device/workload/scope and matching policy limits. Faulted,
unrestored, overheated and malformed trials are rejected. Selection is
a review input with hardware certification NOT_RUN.

The deterministic fixture is explicitly synthetic.
[Replay inputs](../benchmarks/phase5/optimization-fixture.json) · [Ranking](../benchmarks/phase5/optimization-replay.json)
