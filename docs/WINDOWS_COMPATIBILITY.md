# Native MI25 Windows compatibility

The confirmed static obstacle in the two reviewed packages is INF
selection for native device 6860. No physical Windows device has been
tested. Failure to enumerate, missing driver selection, resource failure,
driver start failure and display absence remain separate observations.

Collect actual HardwareIds, CompatibleIds, subsystem, revision, PCI
resources and Device Manager status before selecting a driver candidate.
Code 28 concerns installation/selection, Code 10 concerns device start,
Code 12 concerns resources, and Code 43 reports a failure after start.
Those codes must be observed on the target.
[Microsoft problem-code definitions](https://learn.microsoft.com/en-us/windows-hardware/drivers/debugger/device-manager-problem-codes)

Native signed-driver feasibility remains UNKNOWN. The Azure ID 686C is
a guest configuration. Its installation is unsuitable evidence for a
physical MI25. Windows 11 and Ubuntu 24.04 are the priority qualification
targets. Windows 10 22H2 and Server 2022/2025 require their own signed
matching packages and independent tests.
[Microsoft NVv4 architecture](https://learn.microsoft.com/en-us/azure/virtual-machines/sizes/gpu-accelerated/nvv4-series)

[Dependency matrix](../benchmarks/phase5b/compatibility-matrix.json) · [Analyzed packages](WINDOWS_DRIVER_ANALYSIS.md)
