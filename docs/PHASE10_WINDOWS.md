# Phase10 Windows native-ID qualification reconciliation

Native Windows MI25 driver initialization, WDDM, display output and physical
compute remain **NOT_RUN**. Phase10 retains the existing signed-package research,
exact-device intake and numerical collectors. No driver is installed, no signature
policy is weakened and no firmware identity change is proposed.

## Reconciled original-package evidence

The opening paragraph of `PHASE9_WINDOWS.md` predates its final catalog receipts.
The digest-bound receipts and final section supersede its statement that
Enterprise19.Q1.1 checks are pending. The correct status is prior hosted-runner
catalog-policy PASS, with fresh target policy and all physical gates NOT_RUN.
The [research manifest](../drivers/windows/research-manifest.json) binds each
retained report and signature receipt to its original package acquisition.

| Original package | Retained native matching result | Signature scope | Physical status |
|---|---|---|---|
| PRO Server17.Q4, `22.19.640.2` | Recorded `6860&REV01` row, labeled V320 | Phase6 original INF membership and catalog kernel-policy PASS on hosted NT10.0.26100 runner | Revision match, installation, device start, display and compute NOT_RUN |
| Enterprise19.Q1.1, `25.20.15016.9`, DriverVer2019-01-23 | Recorded `6860&REV00` rows in C0339267 and U0339267; no recorded REV01 row | Both original INF memberships and catalogs PASS in retained Phase9 Windows receipts | Fresh target policy, installation, WDDM, start and compute NOT_RUN |
| PRO23.Q3.1, `31.0.21018.6011`, DriverVer2023-08-24 | Parsed 525 active display model rows; no examined native6860 match | NOT_RUN for nonmatching package | NOT_RUN |
| PRO24.Q2 / Server2022 PRO24.Q2 | No recorded native6860 matching rule | Do not transfer another package's catalog result | NOT_RUN |
| Azure MR5 | Guest-context686C rule | Separate Azure package evidence | Native6860 physical compatibility unestablished |

These revision values identify public PCI matching rules and synthetic scenarios,
not either actual board. The full exact package/INF/catalog SHA-256 bindings
remain in the existing research manifest and receipts; no proprietary package
is copied into source. The newest viable native-ID signed package is unresolved.
PRO23.Q3, additional original OEM releases and target-specific policy remain
bounded follow-up leads, rather than claimed compatible alternatives.

For synthetic Windows11 NT10.0.22631 ProductType1, C0339267 selects
`ati.mfg.ntamd64.10.0.1..14310` and `ati2mtag_R7500DS`; U0339267 selects
`ati.mfg.ntamd64.10.0...16299` and `ati2mtag_R7500`. C's ProductType1 section
does not apply to ProductType3. This is Models-section metadata, not evidence
of proprietary driver behavior, actual PnP rank or Windows11 support.
The distinction between the install sections remains a physical/runtime unknown.

## Existing qualification boundary and Phase10 verification

Review covered the existing Models selection, ordered captured IDs, digest-bound
prior signature observations, exact SetupAPI transaction filtering and explicit
NOT_RUN hardware labels. No confirmed new source defect was identified in that
bounded review, so this workstream adds no driver source patch or redundant
qualification feature. It does not claim an exhaustive code/security audit.

Phase10 locally reran:

```sh
python3 -m unittest tests.test_phase9_windows tests.test_phase6_drivers tests.test_phase6_windows -v
```

Result: **19 tests PASS, zero skips**, using offline/synthetic/retained-report
inputs. The log digest is in
[`reconciliation.json`](../benchmarks/phase10/reconciliation.json).
The existing cached PowerShell executable was then located outside the default
PATH and reran `tests/windows-phase9-smoke.ps1`: PASS, using synthetic CIM/PnP
providers on Linux. No PowerShell installation was performed. That test checks
collector logic, not real Windows PnP providers. The historical Phase9 hosted
Windows CI PASS at source commit
`789ef73a7801f9ef9838f92e00bfa46e69e146e8` remains separate evidence; it is not a
new native-Windows result for Phase10. Current fresh Windows CI, if run, belongs
in the Phase10 CI receipt with its exact source commit.

## Next attended Windows evidence

Follow [the existing read-only intake and attended runbook](PHASE9_WINDOWS.md)
with each original card independently. Capture exact ordered IDs, OS target,
Device Manager problem state, installed INF/version and complete exact-instance
SetupAPI transactions into a restricted external evidence directory. A saved
intake must never be substituted for fresh target identity. Keep original
firmware and independent recovery, and verify unmodified package signatures on
the actual target before any separately authorized candidate trial.

The existing [native compute collectors](WINDOWS_COMPUTE.md) separately cover
DXGI 64-bit dedicated-memory/budget inventory, D3D12 shader addition, DirectML
addition and ONNX Runtime's exact execution-provider binding. Hardware execution
requires current exact LUID binding. WARP and explicit ONNX CPU mode remain CPU
reference evidence. A driver-start result is not a numerical model result.
Record output coverage and numerical comparison before throughput, then thermal
stability and recovery on each card; multi-GPU evidence must bind every board.
Do not change signing policy or infer a need for firmware identity modification
from the unresolved physical state.
