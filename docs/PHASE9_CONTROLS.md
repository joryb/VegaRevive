# Phase 9 offline hardware-control capabilities

The new `control.capabilities` model describes source-supported Linux encoding,
observed driver exposure and unresolved Windows backend requirements separately.
It never imports a hardware writer. Every physical clock, voltage, power, fan
and firmware operation remains disabled during Phase9, including cap reductions
supported by the separate pre-existing administrator-admission implementation.
The new dashboard preview does not invoke that implementation.

## Commands

```sh
python3 -m control.capabilities inspect DEVICE_SNAPSHOT.json
python3 -m control.capabilities inspect WINDOWS_SNAPSHOT.json --platform Windows
python3 -m control.capabilities preview DEVICE_SNAPSHOT.json CONFIGURATION.json
```

Inputs are bounded regular JSON files. Duplicate keys, nonfinite values, unknown
request fields, stale/cross-device bindings and overlapping state modifications
are rejected. A preview may report PASS for encoding validity while reporting
`hardware_execution: BLOCKED` and `hardware_write_authority: false`.
No JSON `VERIFIED` label or claimed board envelope grants authority.

An example configuration shape is shown below. Values are placeholders; obtain
the exact original tuple and encoding ranges from the individual observation.
Do not use sample values as safe operating targets.

```json
{
  "schema_version": 1,
  "binding": {
    "bdf": "ACTUAL_CANONICAL_PCI_ADDRESS",
    "fingerprint": "ACTUAL_64_CHARACTER_DEVICE_FINGERPRINT",
    "basis_sha256": "ACTUAL_CONFIGURATION_BASIS_DIGEST"
  },
  "requests": [
    {
      "control": "core_clock_state",
      "parameters": {
        "level": "OBSERVED_INTEGER_STATE",
        "clock_MHz": "EXPLICIT_INTEGER_RESEARCH_REQUEST",
        "expected": {
          "clock_MHz": "EXACT_OBSERVED_INTEGER",
          "voltage_mV": "EXACT_OBSERVED_INTEGER"
        }
      }
    }
  ]
}
```

Configuration binding hashes identity, the fingerprint, control interfaces,
access identity and selected-cap/PWM configuration. Transient temperatures,
utilization, measured power and current DPM asterisks do not masquerade as a
configuration change. Altering device identity, state tables, allowed ranges,
selected cap or control permissions invalidates the binding.

## Source-supported Linux paths

All consumers are pinned to Linux commit
`adc218676eef25575469234709c2d87185ca223a`. Source digests and URLs appear in
`control/capability-sources.json`.

| Capability | Source behavior | Remaining limitation |
| --- | --- | --- |
| Core, HBM2 and SoC lower/upper DPM bounds | `vega10_force_clock_level` derives minimum/maximum **indexes** using ffs/fls of a state mask, then uploads boot/max levels. | State selection is not a continuous MHz API. SMU admission and the previous allowed state range remain unvalidated. |
| Core per-state frequency | OverDrive uses `s index MHz mV`, guarded by `hwmgr->od_enabled`, and converts MHz to internal10kHz units. | Observed numeric ranges are encoding constraints, not measured safe clock limits. |
| HBM2 per-state frequency | OverDrive uses the MCLK dependency table and `m index MHz mV`. | The driver may update VDDC lookup/index and SoC clock/dependency rows. A single displayed-row rollback cannot certify complete restoration. |
| Core per-state VDDC | Driver checks the supplied mV against its OverDrive min/max. The frequency-only preview preserves original requested VDDC; voltage-only preview preserves original frequency. | Requested VDDC is not proof of applied voltage. AVFS/eFuse curves, regulator behavior and the board-safe operating envelope require hardware evidence. |
| VDDC associated with MCLK | The MCLK tuple's voltage is a **VDDC dependency**, with lookup/SoC side effects. | This does not establish direct VDDCI or HBM2/MVDD rail control. |
| Power cap | `vega10_set_power_limit` sends `SetPptLimit` only when package power tracking is enabled, then returns zero. | Cached cap readback and successful setter status do not prove SMU acceptance or total-board consumption. Existing preview encoding permits whole-watt decreases within reported driver bounds. |
| Workload profile | MI25 and alternate PCI identity paths use different `SetWorkloadMask` encodings. | The driver caches the requested profile. Application on an individual board is unvalidated. |
| Fan PWM | Only described when an unambiguous PWM controller and original mode are actually observed. | MI25 passive cooling, connector electrical characteristics and external airflow remain independently qualified. |

The pinned OverDrive edit routine returns zero for one invalid tuple-size/index
path, even though no intended edit is completed. The SMU sender likewise does
not propagate every non-OK firmware response. A successful write cannot serve
as evidence of effective clocks, voltage, power or complete restoration.

The source also establishes a Linux driver policy gate. At the pinned revision,
`amdgpu_drv.c` sets default `amdgpu_pp_feature_mask=0xfff7bfff` and explicitly
comments that OverDrive bit14 is disabled. `amd_shared.h` defines
`PP_OVERDRIVE_MASK=0x4000`. `amdgpu_device.c` copies the mask to
`adev->pm.pp_feature`, the legacy PowerPlay constructor copies that to
`hwmgr->feature_mask`, and `hwmgr_set_user_specify_caps` sets `od_enabled` when
the bit is enabled. The selected Vega10 early-init case does not explicitly
disable it. This is source-supported eligibility evidence, not a claim about
the currently loaded host mask or a physical MI25's accepted controls.
The model reports the effective mask as NOT_OBSERVED. The Linux PP_FEATURE_MASK
namespace is distinct from the SMU9 FEATURE_* bitmap. No module parameter,
boot option or feature bit is changed here, and no all-bits mask is recommended.

Direct SoC MHz editing, voltage offsets, continuous voltage/frequency curves,
VDDCI/MVDD control, onboard fan-curve programming and binary PowerPlay uploads
are explicitly unresolved/disabled in this interface. DPM asterisks describe
the active state, not the previous forced allowed range.

## Windows backend boundary

AMD's public ADL documentation has pinned declarations for capability and
clock/memory/power queries. That identifies a future API investigation path;
it does not establish MI25 support, a compatible installed driver, reported
units, safe ranges or successful initialization. The pinned modern SDK README
requires Adrenalin25.3.1 or later and references its separate EULA. It cannot
be assumed interchangeable with the historical PRO17.Q4 native-ID candidate.
No ADL binaries are downloaded, redistributed or invoked by this module.
All Windows tuning encodings remain UNRESOLVED and previews are rejected.

## Dashboard

`GET /api/hardware` returns per-device evidence, encoding limits, missing or
malformed interfaces, disabled controls and unresolved display dependencies.
`POST /api/hardware/preview` requires the existing control token, exact same
origin, a bounded JSON body and current uniquely matched device binding. It
does not persist configuration or dispatch hardware work. The interface includes
a visibly disabled Apply button; simulated readings are never constructed here.

The report keeps one through four cards separate and rejects duplicate BDFs or
physical fingerprints. A duplicate does not taint a separately identified card.
No aggregated VRAM is treated as a single allocation.

## Validation

`python3 -m unittest discover -s tests -p test_phase9_controls.py -v` exercises
capability classification, telemetry-independent configuration binding,
malformed/missing controls, clock/voltage/power encoding checks, combined-clock
ordering, duplicate/cross-card isolation, self-approved JSON rejection and
dashboard authentication/CSRF. All observations are labeled synthetic fixtures.
Physical tuning, applied-value readback and complete hardware recovery remain
NOT_RUN.
