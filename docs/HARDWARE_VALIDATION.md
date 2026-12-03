# Hardware validation queue

| ID | Hardware and prerequisites | Procedure and expected result | Failure and recovery | Status |
| --- | --- | --- | --- | --- |
| VR-H01 | D05133, GT 730 if needed, resolved active airflow and power | Record PCB, MiniDP, firmware revision and BIOS options. Boot in stock configuration, collect `./diagnose.sh`, `lspci -Dnnvv` and `python3 -m control list`. Expect one AMDGPU device with usable BARs and no resource errors. | Stop if cooling, power or PCI resources fail. Use diagnostic GPU and restore recorded motherboard settings. | BLOCKED |
| VR-H02 | H01 and electrically verified programmer, card unpowered | Identify exact SPI JEDEC model and capacity from the physical part and datasheet. Record three full separate reads, then use `python3 -m firmware.patcher backup --help` and archive chip model, capacity and digests. | Any variance or detection instability aborts. Recheck chip isolation, orientation and voltages. | BLOCKED |
| VR-H03 | H02 and isolated native gfx900 compute environment | Run `hip/run-smoke.sh HIP_INDEX BDF` then `python3 -m benchmarks.run_gfx900 BDF HIP_INDEX ORIGINAL_ROM`. Expect CPU-correct output on matching BDF. Run `kernels/run-vulkan-probe.sh BDF` with RADV and the Vulkan build kit. | Keep stock firmware. Record build/runtime error and reject incompatible environment. | BLOCKED |
| VR-H04 | H03 plus a reviewed policy and external cooling | Inventory each power/clock node. Use `python3 -m control trial-power --help` for a bounded lower-cap trial. Verify workload, cap readback, temperature and original cap restore. | Abort on faults or unclear telemetry. Preserve history and use journal recovery where identity still matches. | BLOCKED |
| VR-H05 | H02–H04, independently reviewed optional image, explicit authorization | Compare Pro after recovery rehearsal. Record UEFI POST, motherboard setup, GRUB, Linux console, hot-plug, MiniDP, headless boot, compute while display active and a matching Stock workload. | Power off and restore the board's own original using the external programmer and full readback. | BLOCKED |
| VR-H06 | Verified independent module evidence | Compare Hybrid under same conditions. Keep all software, power instrumentation and test inputs pinned. | Reject unqualified transplant or instability. Restore stock with the independent recovery path. | BLOCKED |
| VR-H07 | Multiple validated cards, adequate PSU/airflow and PCIe resources | Enumerate BDF/NUMA, link and BARs; compare independent workloads, sharding, P2P and RCCL using one GPU versus each supported topology. | Remove failed hardware from the test set and record topology. Do not claim merged VRAM. | BLOCKED |

For each run retain kernel, driver, software and ROM digests, exact inputs,
clock/power/temperature time series, correctness, fault evidence and exit
status. Queue entries remain pending until their evidence is collected.

## First boot

Review the H01 airflow, power and PCI prerequisites before booting the
target. Use the observed BDF and a new report path.

```sh
python3 -m validation.hardware discover
python3 -m validation.hardware record VR-H01 BDF card-baseline.json
python3 -m validation.hardware record VR-H02 BDF card-baseline.json \
  --read /archive/card-read-a.rom --read /archive/card-read-b.rom \
  --read /archive/card-read-c.rom --spi-bytes CHIP_BYTES --attestation review.json
```

The H02 review JSON contains `board_label` and explicit true values for
`operator_attests_independent_reads`, `operator_verified_external_recovery`
and `operator_verified_board_identity`. Preserve the original reads and
use the separate backup command. The H02 report verifies matching bytes
and records the operator's provenance. A community digest match is
recorded when applicable.

For H03 prepare the pinned HIP and Vulkan environments. Run as the
attending operator with access to the device and the verified external
tachometer. Supply the board's reviewed thermal ceiling and minimum RPM
in the indicated units.

```sh
python3 -m validation.hardware record VR-H03 BDF card-baseline.json \
  --attended --hip-index INDEX --original /archive/card-read-a.rom \
  --max-temp LIMIT_MILLIC --min-rpm RPM --tach /sys/class/hwmon/hwmonN/fan1_input
```

H03 collects fixed native HIP and Vulkan correctness outputs along with
power, temperature and tachometer samples. It binds the offline digest
recorded in H02 to the attempt and records live ROM hash verification as
pending. H04 through H07 have dependencies in the runner and retain the
manual procedures above. Validation reports provide no write authority.
