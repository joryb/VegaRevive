# Cooling

The passive D05133 heatsink requires a verified external airflow path.
Record fan model, ducting, tachometer, inlet and per-card sensors before
loading the card. Verify header voltage and pinout by exact board evidence.
The cooling advisory module reports missing tachometer or sensors and
produces continue, request-max-cooling or suspend-workload decisions.

`control.cooling_supervisor` adds a per-card policy with configurable
temperature ceilings, fan duty curve, hysteresis, minimum tachometer
speed, maximum sample age, heartbeat interval and fresh-sample recovery.
A supervisor treats thermals, tachometer and fan duty acknowledgement as
separate inputs. Missing or stale required input, a thermal ceiling or a
failed controller response requests maximum cooling and suspends
workload admission. Recovery requires multiple advancing sample sets.
Consumers can poll `permits_work(now)`, which expires after the earlier of
the heartbeat or the oldest required sensor's freshness limit.

The included `SimulatedFan` injects a disconnected controller or an ignored
command. A tick returns the requested and confirmed duty, reasons,
workload suspension state and transition marker for event collection.
Only the simulator is available. A hardware adapter, independent
electrical and thermal protections, and live workload interlocks remain
physical validation work.
