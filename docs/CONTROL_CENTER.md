# Control Center

Run `python3 -m dashboard` for live telemetry at
`http://127.0.0.1:8765`. The viewer labels unavailable values. It shows no
control widgets for unsupported writes. Run `python3 -m control list` or
`inspect BDF` for machine-readable driver interfaces and sensors.

The local CLI can run an authorized lower-cap experiment with per-card
bounds and a timeout. It restores the original cap on completion or an
observed normal failure. An interrupted process can leave a durable journal.
Run `python3 -m control recover --help` for the local recovery command.
The default viewer serves read-only inventory. For a local simulated trial,
create a private token file and pass it explicitly.

```sh
token_file="$(mktemp "${XDG_RUNTIME_DIR:-/tmp}/vegarevive-token.XXXXXX")"
python3 -c 'import secrets; print(secrets.token_hex(32))' > "$token_file"
python3 -m dashboard --simulation-token-file "$token_file"
```

Paste the token into the local form to run three synthetic samples. The
server checks the loopback Host, same Origin and bearer token, validates
the JSON workload name, and records the trial ID and result. Recent
synthetic results are held in memory. Production job management and
hardware control remain pending.
