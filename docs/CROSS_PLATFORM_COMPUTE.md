# Cross-platform compute validation

The Windows diagnostic scripts collect controllers, observed hardware IDs,
driver metadata, configuration errors, motherboard and BIOS identity,
RAM and recent GPU-related system events. Unavailable sensor fields are
null. WMI AdapterRAM is retained as an explicitly untrusted uint32 value
for a 16GB card. Native DXGI 64-bit capacity and per-device allocation
remain future collectors.

```powershell
./windows/diagnose.ps1 -OutputPath diagnostics.json
./windows/driver-inspect.ps1 -PackagePath C:/DriverPackage
./windows/validate.ps1 -OutputDirectory qualification
./windows/export-report.ps1 -Directory qualification
```

The validation script records dxdiag XML and leaves compute NOT_RUN.
The enumeration wrapper requires the exact expected executable digest and
offers named Vulkan/OpenCL enumeration arguments. Numerical GPU execution
remains a separate requirement.

The dashboard can import a saved Windows report with
`python3 -m dashboard --windows-report diagnostics.json`. The panel is
labeled imported observation and preserves unavailable values. Linux uses
live sysfs. Hardware write controls remain unavailable in this interface.

Use the same locked small GGUF model and numerical input definitions on
both operating systems. Record actual GPU selection and outputs. Import
success, enumeration and CPU results do not qualify Windows GPU compute.
The shared workload manifest lists missing device-bound Windows collectors.
[Windows workloads](../benchmarks/phase5b/workloads.json) · [Linux workloads](../benchmarks/phase5/fixed-workloads.json)

The shared OpenCL probe is now implemented in `compute/opencl_probe.py`.
It uses the operating system ICD loader and OpenCL 1.2 entry points. PCI
selection requires the documented `cl_khr_pci_bus_info` extension, exact BDF,
AMD vendor ID and GPU device type. Ambiguous identity blocks execution.
The fixed kernel writes 64 values identical to the Vulkan fixture's
reference definition. Every output is checked, including NaN rejection.
Resources are released on failure and an outer process enforces a timeout.
A CPU device can be selected only with the explicit fixture flag.

```sh
python3 -m compute.opencl_probe --list
python3 -m compute.opencl_probe --pci 0000:03:00.0
python3 -m compute.opencl_probe --cpu-fixture
```

The current development host's loader reports zero devices. The inventory
check passed and the requested-device run is BLOCKED. Synthetic ABI tests
exercise output verification, cleanup and device-selection rejection.
These results establish no CPU ICD or physical GPU numerical pass.
[Observed host inventory](../benchmarks/phase5b/opencl-host-inventory.json) · [ABI source pins](../benchmarks/phase5b/opencl-abi-sources.json) · [Khronos PCI identity query](https://registry.khronos.org/OpenCL/specs/unified/refpages/man/html/cl_khr_pci_bus_info.html)

The read-only dashboard starts without POSIX admission modules. Windows
simulation-token handling remains disabled until equivalent token-file
security checks exist. Linux simulation retains its existing ownership
checks. Hardware writes remain disabled on both dashboard paths.

Windows enumeration also queries PnP entities for 6860, 6861 and 686C.
Unmatched functions remain visible even if no Win32_VideoController record
exists. Reports classify observed Device Manager errors without inferring
compute readiness. The dxdiag collector requires an XML file and retains
its reported driver model, feature levels and display-memory strings.
Those strings do not replace a native DXGI allocation test.
