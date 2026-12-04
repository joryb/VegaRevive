# Stock thermal qualification

`control.thermal` provides read-only acquisition and attended process
supervision. It changes no fan, clock, voltage, power or firmware setting.
The control path remains independent of the existing administrator-owned
runtime admission mechanism.

Both MI25 cards have passive enterprise heatsinks. Board labels, manufacturing
identifiers, original firmware, sensor sets and monitoring policies must be
recorded independently. Different PCB laminate colors provide no evidence of
identical electrical or firmware behavior.

Before loading a card, the attending operator verifies the PSU, actual power
connectors, dedicated forced airflow and independent external cooling
feedback. No fan-header pinout or voltage is inferred. An unavailable
external tachometer blocks this automated load runner. A suitable separately
verified controller can expose feedback through hwmon; this module does not
configure its electrical interface.

The monitoring policy must identify the board and live device fingerprint,
include an explicit ceiling for every exposed temperature input, power
telemetry ceiling, tachometer minimum, freshness bound and review evidence.
There are no default physical operating limits. Limits are monitoring abort
criteria supplied after independent board-specific review. The 150/175/200/
250/300 W research targets do not populate this policy.

Values are acquired from AMDGPU sysfs/hwmon. Temperature units are millidegrees
Celsius, power units are microwatts and clock-sensor inputs are Hz. Power's
source node and label are recorded, so an ASIC sensor is not automatically
represented as total board power. Missing hotspot, HBM or VRM sensors remain
unavailable; they are not estimated. DPM state text is retained separately
from exposed frequency-sensor measurements. Clock drops alone do not prove a
particular throttling cause.

The runner checks device identity, positive finite telemetry, every required
temperature, power, external RPM and fresh acquisition time. A bounded kernel
journal cursor tracks new AMDGPU/DRM reset, timeout and fault messages.
Unreadable or partial journal access, a missing cursor at admission, excessive
journal volume or a communication error blocks continuation. Logs retain the
observation boundary and do not prove the absence of unlogged hardware faults.

During execution the supervisor polls at 250 ms, writes bounded telemetry
gzip JSONL, captures bounded stdout/stderr, enforces timeout and cancellation,
and terminates the owned process/session on failure. Failed cleanup causes
FAIL. Process termination cannot itself certify kernel recovery after a GPU
hang; retain evidence and inspect the driver before resuming.

Progressive Stock stages are 10 seconds, 60 seconds, 30 minutes, 2 hours,
8 hours and 24 hours. Each requires the previous stage. They use the
source-owned `hip/run-stability.sh` collector with a 16x16 LDS-tiled FP32
GEMM and a full CPU-reference comparison after every GPU result. Duration,
selected BDF, native gfx900 architecture, output count, iteration count and
cancellation state must match before admission. Native numerical work is
continuous between validation and transfer steps; actual kernel duty cycle
and sustained throughput remain physical measurements, not assumptions.

Telemetry is polled continuously and written at one-second intervals to
bounded gzip JSONL. The state records read-completion monotonic time and
acquisition duration. Hardware sensor timestamps are unavailable. A fresh
sysfs read does not independently prove that hardware refreshed its sensor
value; this limitation remains explicit. Exposed sensor labels are retained.

Every attempt invalidates its earlier PASS and dependent results before
launch. A separate watchdog shares the new workload session and kills that
session if its supervising parent disappears. An interrupted attempt cannot
silently retain an old successful qualification. Output and compressed
telemetry digests are checked again when reloading successful evidence.

Physical certification remains NOT_RUN in these operator records. No
JSON document authorizes live tuning or firmware writes. A separate reviewed
hardware policy and explicit authorization are required after the stock
baseline. Preserve at least one card as the stock firmware reference.

Synthetic regression tests exercise stale and missing sensors, NaN power,
future timestamps, changed identities, driver faults, loss of cooling,
operator cancellation, timeout, evidence corruption and failed cleanup.
Their scope remains SYNTHETIC_PASS.

The watchdog now requires an independently expiring monitoring heartbeat.
A supervisor that remains alive but stalls on a sensor read cannot retain
its workload lease. The heartbeat is replaced atomically after successful
checks. This supplements supervisor-death and workload-timeout handling.
Stopping an owned process does not independently prove kernel recovery.
