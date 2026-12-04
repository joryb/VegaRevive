# Multi-GPU execution

The native collectors accept one to four explicit HIP-index/PCI-BDF pairs.
Each index is rechecked against the actual BDF and native gfx900 identity.
Transfer results distinguish pageable/pinned, synchronous/asynchronous,
local copy, explicit host staging and peer-access-enabled routes. A peer
enabled API result does not establish the physical PCIe transport. RCCL
logs preserve transport information separately from numerical correctness.
No aggregate VRAM is presented as one allocation.

```sh
hip/build-collectors.sh HIP_PREFIX NEW_BUILD RCCL_LIBRARY_DIRECTORY
python3 -m hip.collectors NEW_BUILD/rccl-probe --sha256 BINARY_SHA256 --library-dir HIP_LIB --library-dir RCCL_LIB --device 0 0000:03:00.0 --device 1 0000:04:00.0 --bytes 4194304 --repeats 5 --output NEW_REPORT
```

`control.engine` adds a persistent cooperative queue. Its registered kinds
are `hip-transfers` and `rccl`. A request includes a bounded ID, exact device
pairs, bytes, repeats, explicit per-card memory budget, binary path/hash and
isolated library directories. Physical dispatch requires each selected
card's independent Stock baseline and thermal policy. Cards are reserved
atomically and independent jobs can execute concurrently. Conflicting jobs
wait; unavailable cards and insufficient free VRAM block admission.

```sh
python3 -m control.engine PRIVATE_QUEUE --simulation submit synthetic-job.json
python3 -m control.engine PRIVATE_QUEUE --simulation run
python3 -m control.engine PRIVATE_QUEUE --simulation show
python3 -m control.engine PRIVATE_QUEUE --board STATE_A --board STATE_B submit job.json
python3 -m control.engine PRIVATE_QUEUE --board STATE_A --board STATE_B run --attended
python3 -m control.engine PRIVATE_QUEUE cancel JOB_ID
python3 -m control.engine PRIVATE_QUEUE --board STATE_A --board STATE_B recover --owned-processes-stopped
```

Simulation never runs GPU code. Physical jobs use the source-owned launcher
and exact numerical result validator. Timeouts and cancellation terminate
the owned process session. Failed cleanup retains reservations until an
operator verifies stopped workloads and explicitly recovers them. The
thermal watchdog expires its monitoring heartbeat if the supervisor stalls.
It also terminates descendants if its supervisor exits.

Reservations coordinate participating VegaRevive processes. External
applications and separately selected tuning state directories are outside
that coordination. Model tensor/pipeline parallelism, transparent sharding
and recovery of a failed kernel inside the driver are not implemented.
Boards C/D can be recorded independently when obtained; only A/B have been
reported as arrived. Keep one board as the original reference for later
firmware experiments.
