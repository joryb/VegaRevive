# Brown vs green · matched FP32 workloads · 2026-12-20

All 16 short trials passed with 122,678 products and 32,159,301,632 checked
values. No new kernel messages appeared. The difference between boards
depended on the workload. At K=3072, performance differed by 0.3%, within
the spread of repeat runs. There is no clear winner at that point.

Each cell lists brown / green. Power is the sample mean. Core is the median.

| K | Effective GFLOP/s | Core MHz | GPU W | Peak hotspot °C | Brown rate vs green |
|---:|---:|---:|---:|---:|---:|
| 512 | 220.63 / 353.10 | 300 / 852 | 23.86 / 41.38 | 36 / 31 | −37.5% |
| 2048 | 698.77 / 730.68 | 784 / 852 | 58.12 / 66.05 | 46 / 36 | −4.4% |
| 2240 | 772.60 / 860.65 | 713 / 852 | 62.05 / 72.31 | 47 / 38 | −10.2% |
| 3072 | 1027.63 / 1024.55 | 1157 / 1167 | 84.60 / 88.03 | 52 / 40 | +0.3% |

Only K=3072 gave overlapping frequencies within the comparison tolerance.
Across 77 matched pairs the median clocks were 1158 / 1162 MHz, memory
945 MHz, and VDDGFX 925 / 931 mV. Median paired difference was 6 mV.
Brown's maximum sampled core was 1182 MHz, below the listed P5–P7
frequencies of 1269, 1350 and 1500 MHz. Their availability under other
workloads remains unknown.

Brown had higher verified throughput per reported GPU watt in these trials,
with green also driving the desktop. Brown's hotspot was 12°C warmer at
K=3072. Airflow, sensor offsets and cooling contact remain uncontrolled.
No tuning is justified from this alone. The 110 W cap was never approached
in the lightest test. A causal performance penalty for that cap cannot be
isolated by comparing two different boards at their existing settings.

## Method and limitations

The 64 CU trial driver was active on both MI25s. HIP index 1 mapped to brown
03:00.0 and index 0 to green 06:00.0. Green also drove the Ubuntu desktop.
Both used automatic DPM, their existing 110 W and 260 W caps, and the shared
GPU temperature fan service. The PSU is an operator-reported EVGA SuperNOVA
G2 1300 W. The GPU sensors cannot measure whole-system or wall power.

For each K we ran the [guarded FP32 check](../README.md) on one card at a time
in brown, green, green, brown order. Two 10 s trials per board. We tested K
512, 2048, 3072, then added 2240 to inspect the transition near 852 MHz.
For K above 512 use the medium patch with both inner dimension constants set
to K. The CPU checked every element of each 512 × 512 output. The [brown
study](../brown-curve/README.md) 105 W software stop remained active.
We excluded K=4096 after the earlier guard stop.

Rates are means of the two end-to-end verified rates, counting 2 × 512² × K
operations per product. They include transfers, CPU checking and synchronization.
Power and clock statistics pool readings from 1.5 to 9.5 s after monitoring
admission. Peaks include startup and cleanup. Voltage matching processes brown
samples chronologically within K and takes the nearest unused green sample
within 10 MHz and at identical memory clock. These are sequential sysfs
readings. Neither the reported millivolts nor the matched samples establish
physical rail accuracy, independent observations or a safe tuning margin.

[Samples](samples.csv) use elapsed time relative to admission, MHz, mV, °C,
GPU-reported watts and fan RPM. [Run summaries](runs.json) include the elapsed
collector time, number of verified products, submit/sync time and maximum
interval between monitor samples in seconds.
