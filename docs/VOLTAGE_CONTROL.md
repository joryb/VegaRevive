# Voltage control

The parser exposes VDDC lookup entries, per-state dependency indices, AVFS
fields, boot rail requests and ATOM voltage-object modes. The runtime
planner supports offline edits of legacy per-state frequency and voltage
tuples. Treat the reported tuple as a requested operating point and
compare actual voltage with the identified rail and concurrent workload.
The HBM2 dependency may change the VDDC lookup and SoC rows. Details
and blocked writes are recorded under [Runtime adapters](RUNTIME_ADAPTERS.md).
