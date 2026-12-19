# Attended first boot with MI25-A and MI25-B

The `validation.stock` runner prepares each physical board independently.
Keep both cards on their original firmware during initial qualification.
The procedure does not install a driver, flash firmware, tune voltage or
change a power limit. Production installation and runtime controls retain
their independent gates.

Run from the VegaRevive source or staged SDK using an unprivileged account.
Use a diagnostic display card if needed. Confirm exact board identity,
serial, manufacturing identifier and observed PCB color separately.

Create a private evidence parent outside the source repository. Replace
capitalized values with observations, never assumed values from the other
card. Board state and original backups occupy separate directories.

```sh
umask 077
VEGA_EVIDENCE="$HOME/vegarevive-evidence"
mkdir -p "$VEGA_EVIDENCE/originals"
chmod 700 "$VEGA_EVIDENCE" "$VEGA_EVIDENCE/originals"

python3 -m validation.stock init "$VEGA_EVIDENCE/state-MI25-A" \
  --board MI25-A --serial ACTUAL_SERIAL_A --manufacturing ACTUAL_MFG_A \
  --pcb-color OBSERVED_COLOR_A --operator OPERATOR_NAME
python3 -m validation.stock plan "$VEGA_EVIDENCE/state-MI25-A"
```

The operator has EVGA 1300 W and 750 W supplies (2050 W combined nameplate).
Their ratings are not a verified common DC budget. Review each exact PSU model,
12 V rail/cable ratings, protection behavior and cable topology independently.
Verify the board's actual auxiliary connector pinout and keying against its
manufacturer documentation; EPS/CPU and PCIe cables are not interchangeable.
Use only modular cables approved for the exact PSU model. Before energizing,
have a competent operator verify wiring/pinout with appropriate unpowered checks.
Do not split one card's slot and auxiliary supply across independent PSUs without
an independently engineered isolation/power-sequencing arrangement. A second PSU
requires reviewed synchronization, grounding and fault behavior; do not improvise
live wiring or adapters. No particular MI25 connector variant is assumed here.

Before running load, verify PSU capacity, actual connector wiring, dedicated
forced airflow and a safe external tachometer/controller. The following
attestation records the physical inspection; it proves no thermal capacity.

```sh
python3 -m validation.stock inspect "$VEGA_EVIDENCE/state-MI25-A" \
  --psu-verified --connectors-verified --forced-airflow --attended
```

Identify the exact SPI chip, capacity and required voltage. Measure programmer
power and logic voltage, verify pin orientation and assess in-circuit
backfeeding. Establish external recovery before modification research.
Obtain three genuinely independent read files per board. Do not reuse the
same file, hard links or one read copied three times. Software checks distinct
files, complete byte equality, format and hashes; physical independence is
operator-attested. The existing [CH341A guide](../firmware/recovery/CH341A.md)
provides the electrical prerequisites. No programming command is included.

```sh
python3 -m validation.stock backup "$VEGA_EVIDENCE/state-MI25-A" \
  --archive "$VEGA_EVIDENCE/originals/MI25-A" \
  --chip-model EXACT_CHIP_MODEL --chip-bytes ACTUAL_CAPACITY_BYTES \
  --independent-reads --programmer-voltage-verified --recovery-verified \
  /path/to/MI25-A-read1.rom /path/to/MI25-A-read2.rom /path/to/MI25-A-read3.rom
```

The runner reuses the original three-read verifier and creates a new
read-only original archive. It refuses to overwrite an existing archive.
Copy the verified backup to independent storage. Filesystem read-only modes
are not proof against an administrator changing the files; hashes are checked
again before numerical execution.

Install one original-firmware MI25 after the physical preparation and backup.
Discover the actual BDF and bind it to that board record. Do not infer HIP
index from PCI order or from the diagnostic GPU.

```sh
python3 -m validation.stock discover
python3 -m validation.stock pci "$VEGA_EVIDENCE/state-MI25-A" 0000:03:00.0
python3 -m validation.stock driver "$VEGA_EVIDENCE/state-MI25-A"
python3 -m validation.stock show "$VEGA_EVIDENCE/state-MI25-A"
```

Replace `0000:03:00.0` with the observed address. PCI qualification requires
native `1002:6860`, initialized AMDGPU identity, a unique device fingerprint
and assigned BAR memory. Driver qualification requires unprivileged KFD and
that device's render-node access. A device, kernel or boot identity change blocks
reuse of live execution evidence until explicit PCI and later stages are repeated.
The PCI rebind accepts the same physical fingerprint and original firmware
and invalidates later results; it rejects a different card. The archived original SPI is bound
to the operator-controlled stock setup; it is not an independent live full-chip
reread after boot.

Prepare each isolated pinned HIP/hipBLAS and TheRock PyTorch environment using
the existing [compute compatibility instructions](COMPUTE_COMPATIBILITY.md).
No global driver installation occurs in this runbook. Check that the selected
HIP index maps to the same BDF. Native collectors enforce this mapping.

### Inventory external cooling

From the source tree, record the fan count and connections you observed.
For example, this command describes five external fans using a mix of
motherboard and PSU power, with the motherboard headers set to maximum.

```sh
python3 -m control.cooling --external-fans 5 --connection motherboard \
  --connection psu --bios-max
```

The command reads Linux hwmon inputs and makes no hardware changes. GPU
inputs are reported separately because a passive card may expose a zero
RPM reading even when external fans are spinning. Other inputs remain
unassigned until you identify the physical fan behind each signal. A
splitter may report only one fan. A PSU connection alone provides no
motherboard RPM signal. The inventory cannot verify speed or authorize a
workload. Continue with the independent tachometer check below.

#### When only GPU fan inputs appear

On an ASUS X99-A with BIOS 3801 and Ubuntu kernel 6.8.0-155-generic,
the stock `nct6775` driver detected an NCT6791D-compatible chip. ACPI
reserved ports `0x290–0x299` for `\_GPE.HWM`, overlapping the driver's
`0x295–0x296` access. The module loaded without exposing a fan sensor.
Check the current boot for this pattern with
`journalctl -k -b --grep='nct6775|conflicts with OpRegion'`.

Keep ACPI resource protection enabled. If no chassis RPM input is
available, an independent USB fan monitor with Linux hwmon support is
one option. Verify that its RPM signal comes from the fan cooling the
selected card. A shared signal cannot establish that all fans are running.
Rerun the inventory and confirm the mapping before supervised testing.

### Verify monitoring

Create a reviewed monitoring JSON outside the repository. Its required keys
are shown below. Null values deliberately fail admission and must be replaced
with independently reviewed abort criteria. Enumerate actual exposed sensors;
include a threshold for every one, with edge temperature mandatory. Missing
sensors must not be invented.

```json
{
  "board": "MI25-A",
  "fingerprint": "COPY_LIVE_FINGERPRINT_FROM_STATE",
  "temperatures_mC": {"temp1_input": null},
  "power_max_uW": null,
  "minimum_rpm": null,
  "maximum_age_s": null,
  "evidence": "Record who reviewed the board-specific cooling and monitoring criteria"
}
```

Identify the external tachometer independently. The sampler rejects GPU
fan inputs and stops if the controller name or resolved path changes during
the session. Confirm the physical mapping again after a reboot. The kernel
journal must be readable without sudo. Arrange missing operating-system
permissions separately rather than treating unavailable fault monitoring as
success. Then verify live monitoring before any numerical load.

```sh
python3 -m validation.stock monitoring "$VEGA_EVIDENCE/state-MI25-A" \
  --policy /path/to/reviewed-MI25-A-monitoring.json \
  --tach /sys/class/hwmon/hwmonN/fanM_input
```

Replace `hwmonN/fanM_input` with the verified numeric hwmon path. Set runtime
paths and the explicitly mapped HIP index. Run only while attending the
system. Invalid readback, thermal/cooling faults, changed device identity,
driver faults and lost monitoring abort workloads. Ctrl-C cancels and cleans
up the owned process/session.

If the policy rejects a sample during supervision, the last line of
`telemetry.jsonl.gz` records the rejection and the triggering sample after
cleanup. A sample that cannot be encoded as JSON is recorded as null.
The accepted sample history excludes this rejected reading. A trace ending
above a power ceiling cannot establish the duration of the excursion.

```sh
HIP_LAB=/path/to/pinned-noble-hipblas-lab
TORCH_LAB=/path/to/pinned-therock-eager-lab
HIP_INDEX=0
STABILITY_BUILD=/path/outside/source/to/native-stability-build

python3 -m validation.stock run "$VEGA_EVIDENCE/state-MI25-A" hip \
  --hip-index "$HIP_INDEX" --hip-lab "$HIP_LAB" --attended
python3 -m validation.stock run "$VEGA_EVIDENCE/state-MI25-A" vulkan --attended
python3 -m validation.stock run "$VEGA_EVIDENCE/state-MI25-A" opencl --attended
python3 -m validation.stock run "$VEGA_EVIDENCE/state-MI25-A" blas \
  --hip-index "$HIP_INDEX" --hip-lab "$HIP_LAB" --attended
python3 -m validation.stock run "$VEGA_EVIDENCE/state-MI25-A" torch \
  --hip-index "$HIP_INDEX" --torch-lab "$TORCH_LAB" --attended

python3 -m validation.stock run "$VEGA_EVIDENCE/state-MI25-A" thermal_10s \
  --hip-index "$HIP_INDEX" --hip-lab "$HIP_LAB" --stability-build "$STABILITY_BUILD" --attended
python3 -m validation.stock run "$VEGA_EVIDENCE/state-MI25-A" thermal_60s \
  --hip-index "$HIP_INDEX" --hip-lab "$HIP_LAB" --stability-build "$STABILITY_BUILD" --attended
python3 -m validation.stock run "$VEGA_EVIDENCE/state-MI25-A" thermal_30m \
  --hip-index "$HIP_INDEX" --hip-lab "$HIP_LAB" --stability-build "$STABILITY_BUILD" --attended
```

Stability stages use the source-owned native gfx900 tiled GEMM collector.
Its build wrapper verifies source and executable digests and checks every
output. Build artifacts remain outside the repository. Timed work does not
start until live monitoring admission succeeds. Actual throughput, clock
stability and thermal equilibrium remain measured outcomes, not consequences
of successful compilation. Later 2h/8h/24h stages require successful earlier
stages and adequate attended operating arrangements.

Repeat the entire sequence for MI25-B with its own serial, manufacturing
identifier, PCB observation, original reads, archive, BDF, HIP index and
monitoring policy. Matching part numbers do not establish matching firmware
or operating limits. Keep one board's original firmware as the comparison
reference during any later separately authorized research.

```sh
python3 -m validation.stock dual-plan \
  "$VEGA_EVIDENCE/state-MI25-A" "$VEGA_EVIDENCE/state-MI25-B"
```

The dual plan requires both independent stock records before transfers,
RCCL and concurrent workloads. It declares no unified VRAM or proven P2P.
Runtime experiments require a subsequent independently reviewed hardware
policy and explicit authorization. Firmware experiments remain separate and
no flashing is authorized by these records.

If a stage fails, stop load and inspect its attempt JSON, stdout/stderr,
compressed telemetry JSONL and kernel faults. Preserve original archives. Correct the
physical or software cause, rerun the failed stage and its dependents, and
retain prior evidence. The runner invalidates later results when an earlier
stage is rerun. Its state hashes detect accidental or unreviewed evidence
changes. Operator-supplied records are not an independent trust authority;
physical certification remains NOT_RUN pending review.

## Phase9 additions — read-only discovery after Stock prerequisites

Do not execute these on the development host as a substitute for the actual
workstation. After each card has its independently verified identity, cooling,
power, three matching original SPI reads and completed Stock driver stage:

```sh
python3 -m validation.commission procedure > commissioning-procedure.json
python3 -m compute.runtime discover > runtime-devices.json
python3 -m control list > observed-controls.json
python3 -m validation.display ACTUAL_PCI_BDF > stock-display.json
```

Use `control.capabilities inspect` on an individual captured device snapshot,
not the whole fleet envelope. Unsupported controls remain disabled. Preserve
per-device DRM/KFD access results; no card inherits another card's permission.
Follow `PHASE9_DISPLAY.md` for separate UEFI, DRM/EDID, link and visible-output
checks and `PHASE9_WINDOWS.md` for captured revision/INF/SetupAPI procedures.
The new REV00 Enterprise19.Q1.1 and existing REV01 Server17.Q4 candidates require
exact captured identity and a fresh target-policy check before a separately
authorized attended driver trial. A signed INF is not successful device start.

Modern HIP binaries are now available as an optional local artifact; they
require the matching isolated runtime. Use the existing named numerical
collectors under the reviewed monitoring policy before any model execution.
No Phase9 command authorizes clocks, voltage, permanent power or firmware writes.

## Phase11 target and community runtimes

The current target is an ASUS X99-A with two MI25s initially and three planned.
Collect the actual CPU (E5-2680v4 or E5-2690v4), negotiated links and NUMA topology;
do not assume x16/x16/x8 wiring from slot appearance. Begin with one stock card.
The EVGA1300W and750W supplies require independent connector, DC load and
power sequencing review; their nameplate ratings are not an approved combined
GPU budget. Initial32GB host memory constrains model offloading separately from
per-card16GB VRAM.

```sh
python3 -m validation.commission procedure
python3 -m validation.stock discover
python3 -m compute.runtime discover
python3 -m validation.display ACTUAL_PCI_BDF
python3 -m rocm.community list
python3 -m benchmarks.community --help
```

Discovery is not workload admission. Complete original backups, cooling/power,
per-device access and numerical correctness gates before attended inference.
See PHASE11_DEPLOYMENT.md for immutable layer staging and passive loader checks.
The published container CLI must not be used as a supposedly passive version
probe: its source initializes backends before parsing the version option.
No firmware or runtime tuning writes are authorized by these commands.
