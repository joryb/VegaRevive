# Runtime cap experiment

An authorized operator must establish the safe board envelope before issuing
any cap change. Record the photographed PCB, verified original ROM and
attachment point of the monitored sensors. Confirm external cooling works
and that the relevant hwmon cap and declared limits read correctly. Never
reuse another card's envelope solely because it has the same model.

Use the card's PCI BDF and the exact digest from `python3 -m control inspect BDF`.
The policy JSON has `validation_status` set to `VERIFIED` only after operator
review, with `fingerprint`, `bdf`, a nonempty `evidence` reference,
`min_cap_uW`, `max_cap_uW`, and `max_temps_mC`. The last is an object keyed
by required driver sensor names, with temperatures in millidegrees Celsius.
Provide the index established from HIP-to-PCI enumeration. The guarded
trial only reduces the current cap, requires power telemetry and active
thermal sampling, verifies readback, runs a known native gfx900 vector
correctness check and tries to restore the original cap. A short
correctness test cannot verify sustained power enforcement.

Inspect the resulting record under `/var/lib/vegarevive/trials/BDF`.
If pending.json remains, stop test workloads and resolve device identity,
disappeared controls or drift before attempting recovery. If the command
cannot reliably restore, use a controlled stock-state restart after logging
evidence. This CLI cannot recover a locked or unresponsive host.
