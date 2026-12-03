# AutoTune

The existing offline cap ladder ranks repeat measurements with matched
card and workload evidence. The experimental optimizer independently
exercises baseline measurement, repeated candidate trials, rollback,
resumption and profile export on a deterministic simulated GPU.

Save a search specification and run
`python3 -m control.research optimize SEARCH.json --directory SEARCH_STATE --max-new 4`.
Repeat the same invocation with the same specification and state directory
to continue. A typical synthetic specification is:

```json
{
  "gpu": "synthetic-1",
  "workload": "inference",
  "objective": "efficiency",
  "repeats": 3,
  "rounds": 3,
  "axes": [
    {"name": "cap_W", "step": 5},
    {"name": "voltage_mV", "step": 10},
    {"name": "memory_MHz", "step": 20},
    {"name": "soc_MHz", "step": 25}
  ],
  "faults": {"2": "incorrect"}
}
```

Objectives include throughput, performance per watt, lowest power subject
to an explicit `minimum_throughput`, memory bandwidth and latency. Each
coordinate evaluates two neighbors around the same origin with bounded
steps. The model couples effective memory throughput with SoC and
voltage, power and thermal conditions. The optimizer stops on a failed
baseline, missing rollback or a round with no meaningful improvement.
Simulated faults cover ignored requests, incorrect output, overheating,
cooling failure, timeouts, GPU resets and disappearance.

The ledger stores the exact specification digest and replays all
deterministic outcomes when resuming. Exported profiles carry
`hardware: synthetic` and `certification_status: NOT_RUN`. Simulator
ranges are test inputs only. Physical AutoTune, profile persistence on
hardware and hardware-certified clock, voltage and cooling envelopes
require measured card-specific support.
