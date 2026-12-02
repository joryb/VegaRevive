# Control Center

Run `python3 -m dashboard` for live telemetry at
`http://127.0.0.1:8765`. The viewer labels unavailable values. It shows no
control widgets for unsupported writes. Run `python3 -m control list` or
`inspect BDF` for machine-readable driver interfaces and sensors.

The local CLI can run an authorized lower-cap experiment with per-card
bounds and a timeout. It restores the original cap on completion or an
observed normal failure. An interrupted process can leave a durable journal.
Run `python3 -m control recover --help` for the local recovery command.
The viewer has no tuning, job launch, service restart or remote write route.
