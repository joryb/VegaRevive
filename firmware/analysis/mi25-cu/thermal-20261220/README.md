# Dual MI25 FP32 stability · 2026-12-20

**30 minutes passed at moderate load. Heavy load stopped at a power limit.**
The [workstation checkpoint](../kernel/wathai/README.md) was used with both
64 CU trial cards, MiniDP active and automatic cooling. No tuning changes.
This is an attended measurement of the modified driver. It does not grant
stock qualification, full HBM coverage, multi-GPU communication coverage
or approval to increase limits.

The native gfx900 collector ran independently on brown (03, HIP 1) and
green (06, HIP 0) at the same time. Each iteration multiplies 512 × K and
K × 512 FP32 matrices and compares 262,144 outputs with an exact CPU reference.
The two patches describe alternative K values relative to hip/stability.cpp.
Wrapper source and executable hashes were checked at launch.

| K | Stages | Outcome |
|---|---|---|
| 512 | 10 s each, then 10 s dual | Passed |
| 8192 | 10 s dual, then attempted 60 s | First passed. Second stopped after 13.8 s of monitoring. |
| 2048 | 10 s, 60 s and 1,800 s dual | All passed |

The supervisor observed 111 W on brown against 110 W. Both jobs stopped
and cleanup passed. This sample cannot establish excursion duration.
The 60 s attempt peaked at 56°C and 64°C junction on brown and green.
No cutoff was relaxed. Both cards cooled and logs were checked before restarting
at K=2048. Heavy load remains unqualified.

## Simultaneous 1,800-second run

| Board | Verified products | Peak edge / junction / HBM °C | Mean / peak W | Mean busy |
|---|---:|---|---|---:|
| Brown | 1,181,005 | 39 / 51 / 40 | 59.7 / 74 | 69.4% |
| Green | 1,229,792 | 36 / 40 / 37 | 66.7 / 75 | 68.3% |

631,975,968,768 output values checked with no mismatch. All six temperature
means changed by less than 0.1°C between minutes 20–25 and 25–30.
The Wathai averaged 3,692 RPM (3,333–3,846). No kernel messages during
the sustained run. Both PCIe replay counters read zero at completion.
Both supervisors reported clean exits. No ambient or VRM temperature
measurement was available.

## Monitoring and evidence

Two control.thermal supervisors with independent 2 s watchdog leases each
sampled both cards. A shared cancellation event stopped the peer on failure.
The local adapter used journalctl -k because this host rejected --kernel
during preflight. The first admission failed before load. Subsequent runs
checked the kernel journal and fan service roughly once per second.
Guards required all six temperatures below 70°C, measured GPU power at
or below 110 / 260 W, unchanged caps, expected driver and sensor labels,
PWM4 in manual mode and tach at least 2,000 RPM. Largest observed interval
per monitor was 0.191 s during the 30-minute stage.

[Metrics](metrics.json) includes both successful and interrupted stages.
Temperature arrays use edge, junction, HBM order. Watts are sample mean
and maximum. RPM values are minimum, mean and maximum. Five-minute windows
start at monitoring admission and include startup. Each stage summary uses
its own device monitor. Full telemetry and local scripts remain in the private
dual-thermal-20261220 evidence directory.
