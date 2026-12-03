# Phase 5B engineering report

The Windows workstream uses separate driver inspection, telemetry and
qualification modules and adds Universal to the shared branch catalog.

Downloaded and analyzed the Microsoft-hosted Azure MI25 MR5 ZIP and
AMD PRO 26.Q1 pre-RDNA executable. The inspected PRO INF matches 6861
REV_00 and the Azure guest INF matches 686C REV_00. Neither has 6860.
The actual physical Windows failure sequence remains BLOCKED. No
conclusion that a firmware change is required follows from these two
package-selection results.

Implemented bounded directory/ZIP/EXE/CAB inspection, INF models,
OS/architecture decorations, service directives, PE certificate metadata,
catalog and firmware inventory, package comparison and hardware-ID
matching. Pinned acquisition verifies the original package digests.
Proprietary archives and binaries remain outside Git.

Added Windows PowerShell collectors and read-only signature inspection,
dxdiag collection, digest-bound enumeration wrappers and diagnostic export.
All five production scripts passed PowerShell syntax parsing. Synthetic
CIM tests verify unavailable sensor reporting and event-access failure.
Actual target Windows execution, WDDM, DXGI allocation, OpenCL, DirectX,
DirectML, Vulkan numerics and peer access remain NOT_RUN.

REA certificate decoding encountered its fixed ASN.1 depth ceiling.
OpenSSL recovered certificate subjects, with trust and revocation
verification still NOT_RUN. No modified driver installation or security
configuration change was performed.

Universal proposals retain native identity. The mask-only display change
is rejected with exact source/donor bytes and dependencies. No production
firmware has been produced. Further signed package candidates, Windows
kernel initialization analysis, native DXGI/OpenCL numerical collectors
and physical dual-OS testing remain required.

[Driver evidence](WINDOWS_DRIVER_ANALYSIS.md) · [Compatibility](WINDOWS_COMPATIBILITY.md) · [Universal](UNIVERSAL_FIRMWARE.md) · [Status](../benchmarks/phase5b/STATUS.json)

Implemented a shared OpenCL numerical probe with explicit PCI identity,
fixed outputs, timeout and cleanup. The current ICD exposes zero devices,
so its actual numerical execution is BLOCKED. Synthetic ABI tests pass.
The read-only dashboard no longer imports POSIX-only admission modules on
Windows. New CI covers Windows imports, script parsing and read-only
runner diagnostics. A hosted runner pass is not an MI25 Windows result.

The full offline scope remains PARTIAL. Native DXGI capacity collection,
additional signed package families, timed cross-platform benchmarks and
complete application-specific collectors can be developed further without
physical MI25 hardware. Physical compatibility, operating ranges and
Universal firmware feasibility remain UNKNOWN or BLOCKED.

A final regression pass added unmatched PCI-device collection and rejects
a zero-exit dxdiag process that produces no XML. Synthetic tests cover both
conditions and retain observed WDDM metadata. The SDK archive now includes
Windows scripts and driver-analysis source, while rejecting proprietary
SYS/EXE/ROM members. SDK version is `0.5.0-dev`.
