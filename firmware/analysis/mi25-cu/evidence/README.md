# Archived workstation measurements

The stock CSVs predate the driver experiments. Multiple rows for a run can
describe both monitored cards. Check device mapping before attributing
throughput. These are not paired before-and-after performance results.

The 60 and 64 JSONL files record the [short-test guard](guard.py) samples
for the per-CU probe and BLAS smoke tests. Each record holds Unix time
and a device map. Keys 03 and 06 denote brown and green PCI buses.
Values are edge, junction and memory temperatures in millidegrees Celsius,
followed by sampled power and configured cap in microwatts. Sampling can
miss short spikes. The guard does not measure external fan speed.

The [probe](../coverage.cpp) targets gfx900 using HIP. It defaults to
60 CUs. Compile with -DEXPECTED_CUS=64 for the 64-CU trial. The recorded
runs used Clang 17 and the locally staged ROCm runtime. No firmware or
model files are included here.
