# PowerPlay and driver controls

| Field or interface | Evidence | Limit |
| --- | --- | --- |
| PowerTune socket limit | 110 W MI25 sample, 170 W WX. Pinned driver maps it to MaximumPowerDeliveryLimit. | Does not establish total board consumption, sustained PPT, or PSU sizing. |
| VBIOS DPM tables | Core, memory, SoC, display and multimedia dependencies, rail indices and thermal fields decoded. | SMU admission and applied behavior require telemetry and numerical workloads. |
| Driver OD max | Pinned Vega 10 hwmgr has an engine ceiling of 198000 in 10 kHz units under its non-ACG branch. | Software boundary under that driver condition. It is not a validated frequency target. |
| Runtime hwmon cap | Enumerated by node and reported driver bounds. | Card envelope and matching live readback required. Power sensor scope must be established separately. |
| SoftPowerPlay | Kernel `pp_table` supports upload and power management reinit. | VegaRevive reports the interface only. No raw upload or override controls are enabled. |

UPP has Vega structures and is an independent decoder reference. LACT and
CoreCtrl are management precedents for sysfs discovery and OverDrive. Avoid
multiple writers during testing. AMD SMI and ROCm SMI are optional cross-checks.
The actual MI25 interfaces and permissions remain unverified.

- [AMDGPU power and thermal ABI](https://docs.kernel.org/gpu/amdgpu/thermal.html)
- [Vega 10 PowerPlay code](https://github.com/torvalds/linux/blob/adc218676eef25575469234709c2d87185ca223a/drivers/gpu/drm/amd/pm/powerplay/hwmgr/vega10_processpptables.c)
- [UPP](https://github.com/sibradzic/upp/tree/3db7f14910211a82f8e2fd2f85cfd9ebbfa7192d)
- [LACT](https://github.com/ilya-zlobintsev/LACT/tree/0e88b69dad2557f797052f7268ab04265702607e)
- [CoreCtrl](https://gitlab.com/corectrl/corectrl/-/tree/3d3a46ae33ea86cf8aea3a9cf56aa7a852ec2fd6)
