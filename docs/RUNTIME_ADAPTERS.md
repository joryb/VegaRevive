# Vega 10 runtime adapters

`python3 -m control inspect BDF --adapters` reports observed attributes,
readback, caller write permission where known, units and source references.
`python3 -m control plan BDF ADAPTER REQUEST.json` builds an offline plan
bound to the PCI identity and snapshot digest. It includes proposed steps,
readback checks and any known rollback steps.

| Adapter | Source-level behavior | Local validation |
| --- | --- | --- |
| `power_cap` | The driver accepts integer microwatts and divides by 1,000,000 before dispatch. The cap readback is a selected limit. Power telemetry comes from a separate sensor. | Temporary decreases via the administrator admission path. Physical execution is blocked until a card is reviewed. |
| `voltage_frequency` | Legacy OverDrive exposes GFX clock and HBM2 rows in MHz and mV, with `s` and `m` edits and a separate `c` commit. `r` restores the golden table. Clock and voltage range checks and dependency updates occur in the backend. | Bounded offline requests with an exact expected prior row. Hardware writes disabled. |
| `core_states`, `hbm_states`, `soc_states` | Forced Vega 10 DPM indices become minimum and maximum bounds. The printed asterisk identifies the current SMU-reported index. | Offline preview marks the previous range unavailable. Hardware writes disabled. |
| `performance_level` | Named modes can alter several domains. The Vega 10 peak profile changes the fan-control mode on entry and exit. | Offline preview excludes transitions involving peak. Hardware writes disabled. |
| `power_profile` | The Vega 10 driver caches the selected profile index. PCI device `0x6860` sends `1 << index` to the SMU. The alternate path sends zero for index zero, otherwise `1 << (index - 1)`. | Offline named-preset index with a known original index. Custom coefficients excluded. Hardware writes disabled. |
| `fan_pwm` | The fan control exposes percent-equivalent `0..255` PWM separately from tachometer RPM. Fan attributes depend on driver and board detection. | Offline preview for observed manual or automatic modes. Hardware writes disabled. |
| `fan_curve`, `powerplay` | External fan policy uses a simulator. `pp_table` is a separate binary table interface. | Availability inspection. Hardware writes disabled. |

The HBM2 OverDrive path can update VDDC lookup entries and recompute SoC
dependency rows. A reversible edit of the displayed HBM2 row alone cannot
certify that all internal state was restored. The legacy rows expose a
requested voltage. Correctness, thermal readings and workload telemetry
are needed to establish which requests the SMU applies on a physical card.

In the legacy PowerPlay driver, the PowerTune socket-limit field initializes
the SMU table and the driver's default cap. The driver exposes a cached
requested cap. Vega 10 sends `PPSMC_MSG_SetPptLimit` only when package power
tracking is enabled, and does not propagate the message result through this
setter. Successful hwmon readback therefore confirms driver state only.
Whole-board consumption requires independent measurements.
[PowerTune parser](https://github.com/torvalds/linux/blob/adc218676eef25575469234709c2d87185ca223a/drivers/gpu/drm/amd/pm/powerplay/hwmgr/vega10_processpptables.c#L389-L489)
[Vega 10 PPT handler](https://github.com/torvalds/linux/blob/adc218676eef25575469234709c2d87185ca223a/drivers/gpu/drm/amd/pm/powerplay/hwmgr/vega10_powertune.c#L1113-L1188)
[Legacy cap readback](https://github.com/torvalds/linux/blob/adc218676eef25575469234709c2d87185ca223a/drivers/gpu/drm/amd/pm/powerplay/amd_powerplay.c#L921-L984)

Source provenance includes the pinned [Vega 10 power manager](https://github.com/torvalds/linux/blob/adc218676eef25575469234709c2d87185ca223a/drivers/gpu/drm/amd/pm/powerplay/hwmgr/vega10_hwmgr.c), [AMDGPU sysfs handlers](https://github.com/torvalds/linux/blob/adc218676eef25575469234709c2d87185ca223a/drivers/gpu/drm/amd/pm/amdgpu_pm.c) and [kernel interface documentation](https://docs.kernel.org/gpu/amdgpu/thermal.html).
