# Security

The dashboard binds to IPv4 loopback and checks Host. Use an authenticated
SSH local port forward for remote viewing. The opt-in synthetic trial route
requires an owner-only token file, same-origin requests and a bounded JSON
workload selection. It records the synthetic trial identifier and outcome.

An attended physical power-cap decrease requires a root-owned admission
record at `/etc/vegarevive/admission/<BDF>.json`. Admission binds the
exact policy bytes, live BDF, device fingerprint, kernel version and live
VBIOS hash. The application verifies the fixed smoke-test ELF and executes
it as the admitted unprivileged user. The restore journal is stored under
`/var/lib/vegarevive/trials/<BDF>`. Operator JSON alone grants no write
authority. Coordinate any external tuner before starting an admitted trial.

The development job queue runs its registered CPU fixture as an
unprivileged user. Dashboard requests cannot submit commands or write
hardware. Firmware utilities inspect, compare, back up and preview bytes
offline. [Runtime admission and rollback](RUNTIME_ENVELOPE.md)
