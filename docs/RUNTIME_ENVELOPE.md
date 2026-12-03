# Runtime cap experiment

An authorized operator must establish the safe board envelope before issuing
any cap change. Record the photographed PCB, verified original ROM and
attachment point of the monitored sensors. Confirm external cooling works
and that the relevant hwmon cap and declared limits read correctly. Never
reuse another card's envelope solely because it has the same model.

Run `python3 -m control inspect BDF --adapters --live-vbios` locally. Identify
the HIP index for that BDF with the native runtime. Record both the SHA-256
of the independent SPI backup and the SHA-256 of the VBIOS mapped by the
driver. The mapped VBIOS may be a different length from a full SPI dump.
Missing DRM debugfs data or a missing serial-bearing identity blocks admission.

The operating envelope is a regular JSON file. It contains the matching
`fingerprint` and `bdf`, a nonempty `evidence` reference, reviewed
`min_cap_uW` and `max_cap_uW`, and a `max_temps_mC` object keyed by required
temperature sensor names. Use millidegrees Celsius and set
`validation_status` to `VERIFIED` after review. The requested and original
caps must be whole watts encoded as integer microwatts.

The local administrator reviews the evidence separately and installs
`/etc/vegarevive/admission/BDF.json` under root-owned, non-writable-by-others
directories. The file must be regular, root-owned and only writable by root.
Record the following fields in it.

| Field | Reviewed value |
| --- | --- |
| `schema_version` | Integer `1` |
| `hardware` | `physical` |
| `operation` | `lower-power-cap-trial` |
| `validation_status` | `VERIFIED` |
| `bdf`, `fingerprint` | PCI device and live identity from inspection |
| `kernel_release` | Exact `uname -r` output |
| `runtime_vbios_sha256` | Driver-mapped VBIOS digest from inspection |
| `spi_sha256` | Independently verified physical SPI backup digest |
| `policy_sha256` | SHA-256 of the exact operating-envelope bytes |
| `workload_sha256` | SHA-256 of the reviewed native gfx900 smoke ELF |
| `workload_uid` | Dedicated, unprivileged account UID of at least 1000 |

Build and review the smoke ELF from `hip/gfx900_smoke.cpp` in the isolated HIP
environment. The administrator must place the verified artifact at
`/usr/libexec/vegarevive/gfx900-smoke` with root ownership, mode `0755`,
and a reviewed runtime-library configuration. The runner keeps the reviewed
ELF open and executes it under the selected account, with only its matching
GPU device-node supplemental groups. The executable receives the HIP index
and BDF as separate arguments.

Use the reviewed installation of the CLI from a trusted location. The
authorized local command is `python3 -m control trial-power BDF --envelope
ENVELOPE --microwatts CAP_UW --hip-index INDEX --seconds SECONDS --apply-runtime`.
It records the original state, applies a temporary decrease, checks the cap
readback and thermals, runs the native correctness workload, and attempts
rollback. The result records short correctness and cap readback separately.
Sustained power enforcement and physical certification remain `NOT_RUN`.

Inspect the resulting record under `/var/lib/vegarevive/trials/BDF`.
If `pending.json` remains, stop workloads and resolve device identity,
disappeared controls or cap drift. The authorized local recovery command
is `python3 -m control recover BDF --apply-runtime`. It checks the saved
kernel, device, mapped VBIOS and hwmon identity and refuses unexpected cap
values. Use a controlled stock-state restart and preserve evidence when
software recovery is unavailable.
