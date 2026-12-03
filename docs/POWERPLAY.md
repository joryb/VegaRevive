# PowerPlay and driver controls

| Field or interface | Evidence | Limit |
| --- | --- | --- |
| PowerTune socket limit | 110 W MI25 sample, 170 W WX. Pinned driver maps it to MaximumPowerDeliveryLimit. | Does not establish total board consumption, sustained PPT, or PSU sizing. |
| VBIOS DPM tables | Core, memory, SoC, display and multimedia dependencies, rail indices and thermal fields decoded. | SMU admission and applied behavior require telemetry and numerical workloads. |
| Driver OD max | Pinned Vega 10 hwmgr has an engine ceiling of 198000 in 10 kHz units under its non-ACG branch. | Software boundary under that driver condition. It is not a validated frequency target. |
| Runtime hwmon cap | Enumerated by node and reported driver bounds. | Card envelope and matching live readback required. Power sensor scope must be established separately. |
| SoftPowerPlay | Kernel `pp_table` supports upload and power management reinit. | VegaRevive reports the interface only. No raw upload or override controls are enabled. |

## Vega 10 PowerPlay 8.1 offline inspection and editing

The Phase 3 CLI reports the wire offset, width, raw bytes, revision, units,
lookup dependencies and encoding range for each decoded field. It identifies
the documented platform-capability and fan-parameter bits while preserving
unidentified bits. Unsupported subtable revisions remain opaque. Both
reference ROMs declare the ATOM table revision as 8.1 and the independent
internal `table_revision` byte as 0.

```sh
python3 -m firmware.powerplay_edit firmware/reference/mi25-community.local.rom
python3 -m firmware.powerplay_edit firmware/reference/mi25-community.local.rom --request edits.json
```

This request is a reproducible example for the named MI25 **community** dump.

```json
{
  "source_sha256": "9d00a3517f5dc998684237dca314df52bee1d0f1d04d082b2bf928351c2b8f26",
  "atom_revision": [8, 1],
  "edits": [
    {"path": "gfxclk/entry[0]/clock", "expected_raw": 30000, "value": "300.01", "unit": "MHz"}
  ]
}
```

Named offline proposals cover clock and multimedia dependency rows, voltage
lookup entries and indices, fan tuning fields, PowerTune socket/battery/small
power fields and the OverDrive header parameters. The editor preserves virtual
leakage IDs (`0xff01`–`0xff08`) and leaves voltage-mode flags, shutdown limits,
firmware-controlled profiles, calibration and unknown settings outside its
edit policy. AMD's legacy Vega 10 driver resolves those leakage IDs to
card-dependent voltages before building its SMU table. Voltage re-encoding
and acceptable operating points require separate hardware evidence. [Pinned Vega 10 hwmgr](https://github.com/torvalds/linux/blob/adc218676eef25575469234709c2d87185ca223a/drivers/gpu/drm/amd/pm/powerplay/hwmgr/vega10_hwmgr.c)

The editor checks the input digest, revision, legacy and PSP checksums,
preimage, voltage indices, DPM ordering and field overlap. It reparses the
preview in memory, computes the exact byte diff and checksum compensation,
and verifies that the reverse manifest restores the source bytes. The JSON
contains the compensation delta with no selected checksum byte because the
source images lack a verified patch location. Manifest output is marked
`EXPERIMENTAL`, and the ROM-resident [SMC DPM table](SMC_DPM.md) is read-only.

The UPP cross-decoder test checks every nonreserved scalar UPP emits for the
two local reference ROMs, 290 WX9100 and 282 MI25 fields, by offset, width and
value. VegaRevive explicitly lists 18 offset fields UPP dereferences. UPP also
lists 26 reserved scalars that VegaRevive preserves as opaque bytes. The
shared layouts agree after accounting for those reporting differences. The
UPP Vega 64 and Vega Frontier dump files independently document GFXCLK
revisions 1 and 0 and fan revision 11, alongside the fan revision 12 found on
the two local reference images. [Pinned UPP sources and fixtures](https://github.com/sibradzic/upp/tree/3db7f14910211a82f8e2fd2f85cfd9ebbfa7192d)

```sh
VEGAREVIVE_UPP_SOURCE=/path/to/pinned/upp \
  python3 -m unittest discover -s tests -p test_phase3_firmware.py -v
```

LACT and CoreCtrl provide sysfs and OverDrive precedents. AMD SMI and ROCm
SMI can provide independent telemetry on compatible systems. Physical MI25
availability, permissions and firmware admission still require validation.

- [AMDGPU power and thermal ABI](https://docs.kernel.org/gpu/amdgpu/thermal.html)
- [Vega 10 PowerPlay code](https://github.com/torvalds/linux/blob/adc218676eef25575469234709c2d87185ca223a/drivers/gpu/drm/amd/pm/powerplay/hwmgr/vega10_processpptables.c)
- [UPP](https://github.com/sibradzic/upp/tree/3db7f14910211a82f8e2fd2f85cfd9ebbfa7192d)
- [LACT](https://github.com/ilya-zlobintsev/LACT/tree/0e88b69dad2557f797052f7268ab04265702607e)
- [CoreCtrl](https://gitlab.com/corectrl/corectrl/-/tree/3d3a46ae33ea86cf8aea3a9cf56aa7a852ec2fd6)
