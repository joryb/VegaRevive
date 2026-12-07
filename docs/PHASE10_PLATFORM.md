# Three-MI25 platform readiness

The target is three independently qualified original-firmware MI25 cards with
16GiB nominal VRAM each and an example x16/x16/x8 target. Actual widths have not
been measured. The nominal 48GiB
is distributed across three allocation domains. It cannot satisfy one 20GiB
allocation. Neither PCIe P2P nor a model-sharding backend follows from the
capacity sum. Physical installation, first boot, numerical execution, safe
thermal limits, electrical measurements, scaling and recovery remain **NOT_RUN**.
This document is a future attended procedure; no hardware operation was run to
produce the Phase10 platform tests.

`validation.platform` reuses `validation.stock`, `validation.topology`, the
existing thermal policies, component placement and the existing attended queue.
It adds a three-card readiness report and DC reservation admission. It does not
install drivers or set power, clocks, fans, firmware, registers or kernel options.
The Phase9 limitations in [PHASE9_REPORT.md](PHASE9_REPORT.md) remain applicable.
Retain MI25-A as the original-firmware comparison reference throughout research.

## Electrical and thermal review

Independently review the PSU's usable **DC output** under the actual connector,
rail, cabling, ambient and continuous-load conditions. Record a host DC budget
and a positive non-GPU reserve covering CPU, memory, storage, cooling,
diagnostic/display devices, other loads and margin. Separately review a
worst-case board envelope for every installed MI25, including idle or excluded
cards. A requested SMU socket limit or an ASIC hwmon reading is not a measured
board envelope. PSU nameplate AC input, wall-meter readings, DC ratings and ASIC
sensors must not be added as if they described the same boundary. There is no
default acceptable PSU size or per-card wattage.

The admission equation is:

```
sum(reviewed board DC envelopes for ALL installed MI25s)
    + reviewed host non-GPU reserve <= reviewed usable host DC budget
```

Copy [the rejecting policy template](../benchmarks/phase10/platform-electrical-policy.template.json)
to private evidence, fill actual live board/BDF/fingerprint bindings and each
Stock monitoring policy's `sha256`, and record distinct proposer/reviewer names
with an independent review evidence reference. Review must cover the electrical
envelopes and each exact board-specific thermal/airflow/freshness policy. Values
are integer microwatts (1 W = 1,000,000 uW). A draft containing nulls fails.
The review fields are operator attestations, not independently authenticated
approval or proof of safe hardware. Merely adding a `VERIFIED` label does not
satisfy the strict policy schema. Imported JSON never grants write authority.

Stock monitoring intake now also binds a canonical digest of its embedded
policy document. Existing states can still be read. Before three-card queue
admission, old monitoring intakes lacking `document_sha256` must be repeated;
this intentionally invalidates prior load stages, which must then be rerun.
Changing the reviewed policy hash, embedded thresholds, fingerprint or fleet
membership blocks electrical admission.

Every selected card retains its existing continuous thermal supervision: all
exposed temperature inputs need explicit reviewed abort ceilings, actual edge
temperature is mandatory, ASIC power monitoring must retain its source/label,
and independently identified external tachometer feedback and readable kernel
fault monitoring must work. Missing HBM, hotspot or VRM sensors remain missing.
No value or safe ceiling is synthesized. Review whether the available sensors
are sufficient for the intended physical experiment. The 64MiB Stock pattern
test does not qualify all 16GiB of HBM.

These research-target previews are arithmetic and **unapproved**:

```sh
python3 -m validation.platform power-preview \
  --host-reserve-watts "$REVIEWED_HOST_RESERVE_WATTS" \
  --host-budget-watts "$REVIEWED_HOST_DC_BUDGET_WATTS"
```

The five rows use 150, 175, 200, 250 and 300W per card and report the complete
three-card sum plus the supplied reserve. A mixed preview uses
`--card-watts 150 175 200`. `budget_fits` establishes arithmetic fit only.
No preview populates a reviewed policy or changes a power limit. Measured host
watts remain null. No performance, efficiency or safe-operation claim follows.

## Actual CLI first-boot sequence

Use an unprivileged attending operator on the actual workstation. Prepare
isolated native gfx900 HIP/BLAS and PyTorch environments as described in
[COMPUTE_COMPATIBILITY.md](COMPUTE_COMPATIBILITY.md) and
[PHASE10_COMPUTE_COMPATIBILITY.md](PHASE10_COMPUTE_COMPATIBILITY.md). Do not use
architecture overrides. Use [FIRST_BOOT_RUNBOOK.md](FIRST_BOOT_RUNBOOK.md) for
physical SPI-voltage, programmer/backfeeding and external-recovery details.

Start with one original card and a separate diagnostic display if needed.
Record serial, manufacturing ID, observed PCB and original firmware separately
for A, B and C. Physical preparation must establish correct connectors, forced
airflow, safe external cooling feedback and independent recovery before load.
Acquire three genuinely independent matching SPI reads for each card. Copying
one file three times does not establish independent acquisition.

Set the variables below from actual observations; do not infer values from
another card. The parent evidence directory must be private and outside source.
The following commands create evidence only when the operator later runs them:

```sh
umask 077
EVIDENCE=/srv/host/apps/rea/vegarevive-phase10/platform/physical
mkdir -m 700 "$EVIDENCE"
mkdir -m 700 "$EVIDENCE/originals"
CARD=MI25-A
python3 -m validation.stock init "$EVIDENCE/$CARD" --board "$CARD" \
  --serial "$ACTUAL_SERIAL" --manufacturing "$ACTUAL_MANUFACTURING_ID" \
  --pcb-color "$OBSERVED_PCB_COLOR" --operator "$ATTENDING_OPERATOR"
python3 -m validation.stock inspect "$EVIDENCE/$CARD" \
  --psu-verified --connectors-verified --forced-airflow --attended
python3 -m validation.stock backup "$EVIDENCE/$CARD" \
  --archive "$EVIDENCE/originals/$CARD" --chip-model "$ACTUAL_CHIP_MODEL" \
  --chip-bytes "$ACTUAL_CHIP_CAPACITY_BYTES" \
  --independent-reads --programmer-voltage-verified --recovery-verified \
  "$ACTUAL_READ_1" "$ACTUAL_READ_2" "$ACTUAL_READ_3"
python3 -m validation.stock discover
python3 -m validation.stock pci "$EVIDENCE/$CARD" "$ACTUAL_BDF"
python3 -m validation.stock driver "$EVIDENCE/$CARD"
python3 -m validation.stock show "$EVIDENCE/$CARD"
python3 -m validation.stock monitoring "$EVIDENCE/$CARD" \
  --policy "$ACTUAL_REVIEWED_MONITORING_POLICY" --tach "$ACTUAL_EXTERNAL_TACH_PATH"
```

Repeat for `CARD=MI25-B` and `CARD=MI25-C` using their own observations, reads,
archives, sensor policies and HIP-index/BDF mappings. Follow the workstation's
approved shutdown and installation procedure before adding cards; this project
does not perform installation. After the final three-card boot, explicitly rerun
PCI binding, driver and monitoring intake, then all load prerequisites for each
card. Earlier single-card boot evidence cannot be reused across a changed boot,
kernel or device binding. Preserve previous attempts and original archives.

For each card, map `ACTUAL_HIP_INDEX` to `ACTUAL_BDF` from that boot, then run:

```sh
python3 -m validation.stock run "$EVIDENCE/$CARD" vram --attended \
  --hip-index "$ACTUAL_HIP_INDEX" --hip-lab "$HIP_LAB" --vram-build "$VRAM_BUILD"
python3 -m validation.stock run "$EVIDENCE/$CARD" hip --attended \
  --hip-index "$ACTUAL_HIP_INDEX" --hip-lab "$HIP_LAB"
python3 -m validation.stock run "$EVIDENCE/$CARD" vulkan --attended
python3 -m validation.stock run "$EVIDENCE/$CARD" opencl --attended
python3 -m validation.stock run "$EVIDENCE/$CARD" blas --attended \
  --hip-index "$ACTUAL_HIP_INDEX" --hip-lab "$HIP_LAB"
python3 -m validation.stock run "$EVIDENCE/$CARD" torch --attended \
  --hip-index "$ACTUAL_HIP_INDEX" --torch-lab "$TORCH_LAB"
for STAGE in thermal_10s thermal_60s thermal_30m; do
  python3 -m validation.stock run "$EVIDENCE/$CARD" "$STAGE" --attended \
    --hip-index "$ACTUAL_HIP_INDEX" --hip-lab "$HIP_LAB" \
    --stability-build "$STABILITY_BUILD" || break
done
python3 -m validation.stock run "$EVIDENCE/$CARD" transfers --attended \
  --hip-index "$ACTUAL_HIP_INDEX" --transfer-binary "$TRANSFER_BINARY" \
  --transfer-sha256 "$ACTUAL_TRANSFER_SHA256" --library-dir "$HIP_LIBRARY_DIR"
python3 -m validation.stock run "$EVIDENCE/$CARD" inference --attended \
  --llama-bin "$PINNED_LLAMA_BIN" --model-cache "$LOCKED_TINY_MODEL_CACHE"
python3 -m validation.stock plan "$EVIDENCE/$CARD"
```

Stop at any failure and preserve logs; do not continue manually to later stages.
The runner independently enforces prerequisites. All baseline HIP, Vulkan,
OpenCL, BLAS, Torch and 30-minute thermal checks remain mandatory. Three-card
queue admission additionally requires each card's VRAM and transfer checks.
Inference qualification remains its own recorded stage; three-card model
sharding is a separate workload qualification. Later 2h/8h/24h Stock stages keep
their existing ordered prerequisites and require suitable attended arrangements.

With all three cards installed, check root/NUMA relations, actual negotiated link
widths, BAR resources, KFD and each card's own render access. A global KFD check
does not qualify the other render nodes. x16/x16/x8 is an example target, not an
assumption imposed on discovery. A negotiated x4 reports a target mismatch.

```sh
python3 -m validation.topology
python3 -m validation.commission report \
  --board-state "$EVIDENCE/MI25-A" --board-state "$EVIDENCE/MI25-B" \
  --board-state "$EVIDENCE/MI25-C" --output "$EVIDENCE/commissioning.json"
python3 -m validation.platform report \
  --board-state "$EVIDENCE/MI25-A" --board-state "$EVIDENCE/MI25-B" \
  --board-state "$EVIDENCE/MI25-C" \
  --electrical-policy "$EVIDENCE/electrical-reviewed.json" \
  --job benchmarks/phase10/platform-placement.json > "$EVIDENCE/platform.json"
```

The platform report substitutes observed available host RAM into the placement
input; the committed standalone placement fixture has zero host-free bytes and
fails closed until used with observation. Component placement also accepts an
optional `electrical_budget` document. Neither planner grants execution admission.
The commissioning report now blocks when an old historical baseline remains
complete but its live boot/device binding fails.

## Reproducible three-GPU benchmarks and isolation

[platform-protocol.json](../benchmarks/phase10/platform-protocol.json) fixes
payload=4MiB, five trials and a declared 64MiB device budget per selected card.
It generates three single-card cases, all three pair combinations, one three-card
HIP transfer case and, when supplied, one three-card RCCL case. HIP transfer
collectors already compare every recorded payload and capture pageable/pinned,
host-staged and peer-API routes. Peer capability/API success is not proof of the
physical bus route or real overlap. RCCL correctness/scaling must be measured.

Build the existing collectors outside source with the pinned native environment
and an optional **matching** RCCL library directory:

```sh
hip/build-collectors.sh "$HIP_LAB" "$NEW_COLLECTOR_BUILD" "$MATCHING_RCCL_LIBRARY_DIR"
python3 -m validation.platform prepare-benchmarks \
  --device "$INDEX_A" "$BDF_A" --device "$INDEX_B" "$BDF_B" --device "$INDEX_C" "$BDF_C" \
  --transfer-binary "$NEW_COLLECTOR_BUILD/hip-transfers" \
  --rccl-binary "$NEW_COLLECTOR_BUILD/rccl-probe" \
  --library-dir "$HIP_LIBRARY_DIR" --library-dir "$MATCHING_RCCL_LIBRARY_DIR" \
  --output "$EVIDENCE/manifests"
```

Omit the third build argument and `--rccl-binary` when the matching RCCL runtime
is unavailable; preparation reports RCCL BLOCKED rather than manufacturing
results. Preparation validates actual index/BDF pairs and hashes binaries without
executing them. It writes only a new private external directory. Do not use the
synthetic unit-test artifacts as physical benchmark evidence.

For each prepared case, submit its exact filename through the existing queue:

```sh
python3 -m control.engine "$EVIDENCE/queue" \
  --board "$EVIDENCE/MI25-A" --board "$EVIDENCE/MI25-B" --board "$EVIDENCE/MI25-C" \
  --electrical-policy "$EVIDENCE/electrical-reviewed.json" \
  submit "$EVIDENCE/manifests/p10-stock-transfer-single-0.json"
python3 -m control.engine "$EVIDENCE/queue" \
  --board "$EVIDENCE/MI25-A" --board "$EVIDENCE/MI25-B" --board "$EVIDENCE/MI25-C" \
  --electrical-policy "$EVIDENCE/electrical-reviewed.json" run --attended --concurrency 1
```

Complete isolated single/pair/all cases first. Compare x16/x16 and x16/x8 pair
directions under identical configuration and retain raw timing samples. To test
independent concurrent throughput, submit all three `single-N` manifests to one
fresh queue and run with `--concurrency 3`. This is a separate comparison to
isolated runs, not proof of model-parallel scaling. New manifest/queue directories
avoid overwriting earlier trials. Record source/protocol/binary hashes, runtime
versions, thermal/fault logs, correctness, all timing samples, explicit units and
cleanup before any performance claim.

On hosts with at least three observed MI25s, physical queue admission requires
the complete fleet electrical policy even for a job selecting only one card.
Each job reserves the same full-fleet worst case, so independent jobs cannot
each spend an unreserved host allowance. Every selected card is continuously
monitored by the existing supervisor. Board envelopes are reviewed assumptions,
not hardware-enforced caps or total-board sensors. One queue supplies cooperative
card ownership; arbitrary processes and separately operated queues are outside
this electrical/resource control boundary.

The existing queue preserves reservations for failed cleanup and allows unrelated
cards' independent synthetic jobs to finish. Coupled three-card jobs stop as one
owned workload when any member fails. Shared kernel faults or incomplete fault
observation can require broader stop/review. Process termination does not prove
kernel recovery. Preserve evidence, inspect the actual driver and cooling/power
cause, and rerun affected prerequisites. `recover --owned-processes-stopped`
records explicit operator cleanup confirmation; it performs no hardware reset.
No reset, firmware switch or write is automatic.
