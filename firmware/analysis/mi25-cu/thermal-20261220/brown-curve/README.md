# Brown MI25 clock and power sweep · 2026-12-20

The operator identifies the PSU as an EVGA SuperNOVA G2 1300 W. This is
nameplate information. We did not measure PSU output, wall draw, connector
loading or VRM temperatures. The card still reports a 110 W cap and automatic
DPM. No voltage, firmware, clock, fan or power settings changed.

Only brown (03:00.0, HIP 1) ran the timed collector. Green retained the
desktop. Both cards remained monitored. The [earlier protocol](../README.md)
was extended with a conservative software stop for brown at any sample
of 105 W or above. This cancels the job after observation. It cannot clamp
instantaneous consumption. K=512 uses the original collector. Other K values
use the medium patch with both 2048 constants replaced by K.

| K | Requested s | Median core MHz | Mean / peak W | Peak junction °C | Effective GFLOP/s | Outcome |
|---:|---:|---:|---:|---:|---:|---|
| 512 | 10 | 300 | 23.5 / 25 | 36 | 220 | Pass |
| 2048 | 10 | 781 | 58.1 / 69 | 45 | 697 | Pass |
| 3072 | 10 | 1150 | 84.8 / 95 | 52 | 1024 | Pass |
| 4096 | 10 | 1121.5 | 98.3 / 109 | 52 | — | Guard stopped at 3.04 s |
| 3072 | 60 | 1155 | 85.1 / 97 | 56 | 1029 | Pass |

The stop sample showed 1136 MHz core, 945 MHz memory, 987 mV VDDGFX,
51°C junction and 109 W. Cleanup passed. No numerical pass is claimed for
that job. The subsequent minute verified 38,325 products. Each 15-second
interval completed 9,554–9,594 products. Median memory clock was 945 MHz
and median VDDGFX was 925 mV throughout the minute's analysis window.
The kernel journal had no new entries during the sweep. No explicit throttle
reason was captured. These observations do not diagnose a PSU limit, a
voltage deficit or a safe higher board limit.

[Raw readings](samples.csv) include admission and cleanup. [Summary](results.json)
uses min, median and max for clocks and voltage. Temperature peaks are edge,
junction and HBM. Peaks use all samples. Clock, busy and mean power statistics
use samples from 1.5 s after admission to 0.5 s before the requested duration,
or the final sample on cancellation. The interrupted window contains only ten
samples. Timing is relative to monitoring admission. Effective throughput counts
2 × 512² × K operations per product over the collector's timed loop including
readback and verification. K changes arithmetic intensity, so these rates do
not isolate the effect of clock changes.
