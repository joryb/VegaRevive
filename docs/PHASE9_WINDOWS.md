# Phase 9 Windows driver qualification

The original AMD PRO Server 17.Q4 package remains a **static native-ID candidate** for a device that actually reports `PCI\VEN_1002&DEV_6860&REV_01`. Phase9 additionally acquired original AMD Enterprise19.Q1.1, which contains native **REV00** matching rows. Its catalog/signature verification is pending a separate Windows CI job; it must not yet be called a signed-qualified candidate. Windows driver initialization, WDDM, display output and physical GPU numerical execution remain **NOT_RUN** for both packages.

## Implemented tools

`windows/qualify-driver.ps1` is a read-only Windows 10/11 intake collector. It captures the exact PnP instance, ordered HardwareIds and CompatibleIds, revision/subsystem, installed INF/version/provider, matching ID, observed driver rank, Device Manager problem codes and location paths. Missing properties stay unavailable. Native OS architecture and NT version/build/ProductType/SuiteMask are recorded separately. Windows 11 reports NT10.0; the marketing name must not replace this value.

The collector optionally captures complete SetupAPI sections for the exact instance. It hashes the log before and after reading and rejects a changing or oversized snapshot. An instance ending `CARD_A` cannot inherit `CARD_A2` evidence. Monitor descriptions are collected independently; they do not establish which physical MI25 connector drives a monitor. Use the existing DXGI collector for adapter LUID and dedicated VRAM; CIM AdapterRAM is unsuitable for establishing 16GB capacity.

The Python CLI runs on Linux or Windows without installing drivers:

```sh
python3 -m drivers.windows rank-known intake.json --instance-id 'PCI\VEN_1002&DEV_6860&SUBSYS_XXXXXXXX&REV_01\EXACT_INSTANCE'
python3 -m drivers.windows setupapi setupapi.dev.log --instance-id 'PCI\VEN_1002&DEV_6860&SUBSYS_XXXXXXXX&REV_01\EXACT_INSTANCE'
python3 -m drivers.windows catalog-detail official-detail.html
python3 -m drivers.windows --extractor /absolute/path/to/trusted/7zz qualify /external/cache/original-driver.exe intake.json --instance-id 'EXACT_INSTANCE_FROM_INTAKE' --signature fresh-catalog.json
```

Replace examples with the complete captured instance; wildcard, prefix and fabricated revision matching are unsupported. `qualify` reuses the existing models-only archive inspection. Large driver archives are neither downloaded nor extracted implicitly by ranking. Existing `inspect`, `match`, `compare`, `fetch` and `report` interfaces remain available.

`qualification.py` selects applicable TargetOSVersion Models sections per Manufacturer row before examining IDs. It matches only IDs in the captured lists and preserves their list position. It does not construct hypothetical IDs from a substring or calculate Windows PnP rank. Mixed ProductType/SuiteMask precedence or unknown decorations return UNKNOWN for SetupAPI adjudication. Research priority sorts matching candidates with digest-bound prior catalog observations and driver date/version; **this is not the Windows driver-selection algorithm**.

`setupapi.py` requires the section header, start marker, end marker and exit status before reporting a complete installation transaction. It retains raw status, line numbers, candidate nodes, observed hexadecimal rank, INF/install section, selection markers, errors and warnings. An interior signature error can concern a rejected alternative while the enclosing install succeeds. Installation success still establishes neither device start nor compute correctness. Malformed or partial logs cannot certify physical execution.

## New source-supported eligibility finding

Microsoft documents that the closest applicable TargetOSVersion section is selected per Manufacturer row; a newer section can supersede an older device-matching section. See [TargetOSVersion selection](https://learn.microsoft.com/en-us/windows-hardware/drivers/install/combining-platform-extensions-with-operating-system-versions).

For the retained original PRO Server17.Q4 INF, the selected section for the tested NT10.0 build22631 **synthetic target** is `ati.mfg.ntamd64.10.0...14310`. Its native REV01 row selects `ati2mtag_R7500DS`. The older `ati.mfg.ntamd64.10.0` section selects `ati2mtag_R7500` and is not the applicable row on that target. The meaning and hardware behavior of the DS path remain unresolved; its name does not prove virtualization or physical compatibility.

| Evidence | Value |
|---|---|
| Original publisher OS | Windows Server2016 |
| DriverVer | `10/12/2017,22.19.640.2` |
| Original package SHA-256 | `55520d75c800254b28b0b560fb2ec39d4261cb2dc828b647f94a085fe48ae075` |
| INF | `Packages/Drivers/Display/WT6A_INF/C0319369.inf` |
| INF SHA-256 | `31dd0b39029fb214408154ed8b4b7eed607ee4c98baa276bfdc72d510907276e` |
| Catalog SHA-256 | `c94503c0a7dd5515392c3bcc58eb3e34bb07173dcee0f07365e8bd999618e4ad` |
| Native matching rule | `PCI\VEN_1002&DEV_6860&REV_01` |
| Prior signature observation | Kernel-policy/catalog-membership PASS on Windows NT10.0.26100; retained Phase6 evidence |
| Fresh target signature verification | NOT_RUN |
| Physical revision, initialization and compute | NOT_RUN |

`drivers/windows/qualification-candidates.json` reproducibly ranks nine original-package inventories using an explicitly synthetic REV01 identity and Windows11 target. Only17.Q4 matches in that scenario. Synthetic REV00 now matches Enterprise19.Q1.1; REV06 still has no retained match. `qualification-rev00.json` records the separate REV00 scenario. These fixtures do not identify either physical card. `benchmarks/phase6/windows-catalog.json` binds only the original17.Q4 INF and catalog digests; imported JSON evidence grants no install, firmware or hardware authority.

### New original Enterprise19.Q1.1 metadata candidate

The full original [AMD Enterprise19.Q1.1 archive](https://drivers.amd.com/drivers/firepro/win10-64bit-radeon-pro-software-enterprise-19.q1.1-feb19.exe) was acquired into an external cache:341,988,840 bytes, SHA-256 `da219f318ef46373abe98adbc0f23b6d76441d51dd62e3d4dc802493f48d6bd9`. This is an observed acquisition digest, not an independently published AMD digest. `drivers/windows/research-manifest.json` pins this acquisition and the digest of the models-only report, leaving historical Phase6 evidence unchanged. No package code was executed. Redistribution is not approved.

Both display INFs report `DriverVer=01/23/2019,25.20.15016.9` and describe the matching device as Radeon Instinct MI25. For synthetic Windows11 NT10.0.22631, ProductType1:

| Original INF | Selected Models section | Exact matching ID | Install section |
|---|---|---|---|
| `C0339267.inf` | `ati.mfg.ntamd64.10.0.1..14310` | `PCI\VEN_1002&DEV_6860&REV_00` | `ati2mtag_R7500DS` |
| `U0339267.inf` | `ati.mfg.ntamd64.10.0...16299` | `PCI\VEN_1002&DEV_6860&REV_00` | `ati2mtag_R7500` |

C's ProductType1 restriction excludes it from a ProductType3 server scenario; U's generic section remains a metadata match. This does not establish publisher support or successful installation on any server or Windows11 version. Actual PnP rank, selected package, service initialization and GPU execution remain unknown. No nativeREV01 row is recorded in this package.

`drivers/windows/research/enterprise-19q1-1.json` preserves exact INF/catalog hashes and original matching rows. `.github/workflows/phase9-windows-catalog.yml` separately reacquires the pinned original archive, validates every retained INF/catalog digest and invokes the existing read-only SignTool verifier for **both** C0339267 and U0339267 catalogs. It uploads only JSON evidence, not proprietary package contents. A signature failure fails that job; hardware execution remains NOT_RUN regardless of signature outcome. Prior17.Q4 catalog evidence must never be applied to these different files.

## Additional bounded research

`drivers/windows/phase9-research.json` records URLs, response hashes, exact listed Catalog IDs, acquisition scope, unacquired leads and remaining gaps. HTML response digests identify observations; they are not driver package hashes and dynamic pages need not replay byte for byte.

- The current [AMD MI25 download page](https://www.amd.com/en/support/downloads/drivers.html/accelerators/instinct/instinct-mi-series/instinct-mi25.html) exposes Linux downloads in the inspected page. It does not establish a newer Windows package.
- [Lenovo DS539772](https://support.lenovo.com/us/en/downloads/ds539772-amd-radeon-instinct-mi25-driver) describes MI25 driver1.8.192 for RHEL7x64, dated2019-05-03. Publisher SHA-256 is retained separately from an acquired package digest, which remains null. A direct refresh returned403; prior browser metadata is identified explicitly. The package was not downloaded and is not a Windows candidate.
- AMD [PRO23.Q3](https://www.amd.com/en/resources/support-articles/release-notes/RN-PRO-WIN-23-Q3.html) remains an uninspected package lead. The original [PRO23.Q3.1](https://www.amd.com/en/resources/support-articles/release-notes/RN-PRO-WIN-23-Q3-1.html) workstation package was acquired and parsed:670,842,512 bytes, SHA-256 `66d66234d20a6ac211d2652faa8999a93ad505cf45320818a674b392d493f5bd`. Its525 active display-model rows (u0395307.inf;08/24/2023,31.0.21018.6011) contain no examined native6860 revision match. This is stronger negative metadata evidence than its WX9100 product listing. Catalog signature verification for this nonmatching package is NOT_RUN; no package code was executed. Original report, catalog digests and acquisition lock are retained under drivers/windows/research/.
- The retained [PRO24.Q2](https://www.amd.com/en/resources/support-articles/release-notes/RN-PRO-WIN-24-Q2.html) package has no recorded native6860 match. WX9100 API/family support does not establish MI25 compatibility.
- Official Catalog queries for the exact6860 ID, Radeon Instinct MI25 and Radeon Pro V320 returned the no-results literal. A version31.0.21916.2 lead returned eight official detail records; their listed IDs concern APUs15D8/15E7/1636/164C, with none6860. Product labels and matching version strings cannot replace exact hardware matching. No corresponding CAB/INF/catalog was acquired or signature-verified in this phase. Catalog's “Driver Model” field lists products; it is not a WDDM version.
- The retained Azure MR5 package matches686C in its NVv4 guest context. [Microsoft's driver instructions](https://learn.microsoft.com/en-us/azure/virtual-machines/windows/n-series-amd-driver-setup) do not demonstrate initialization of a physical native6860 MI25.

This is not an exhaustive historical OEM or Windows Update package inventory. Enterprise19.Q1.1 is a newer nativeREV00 metadata candidate with both original catalog/INF pairs verified under the Windows CI runner policy; the newest physically viable native-ID signed driver remains unresolved. INF eligibility, security-policy admission, driver initialization, display support and each compute API require separate evidence. No Phase9 evidence currently justifies a PCI-ID firmware change or a complete WX9100 cross-flash as a Windows prerequisite.

## Attended Windows 10/11 runbook

1. Complete the existing physical board, power, forced-air cooling, three matching original SPI reads, immutable board backup and independent recovery requirements first. Keep both cards on stock firmware. Retain an independent diagnostic display adapter and qualify each MI25 separately. No installation or physical benchmark is authorized by this document alone.
2. Create a fresh evidence directory. Collect the exact instance without changing Windows configuration:

   ```powershell
   Get-CimInstance Win32_PnPEntity | Where-Object PNPDeviceID -match '^PCI\\VEN_1002&DEV_6860' | Select-Object Name,PNPDeviceID,ConfigManagerErrorCode
   .\windows\qualify-driver.ps1 -InstanceId 'EXACT_CAPTURED_INSTANCE' -IncludeSetupApi -OutputPath 'D:\evidence\before.json'
   ```

3. Transfer the report for offline `rank-known`. Require the captured HardwareIds, CompatibleIds and complete NT target properties. If the physical revision does not match a retained eligible row, stop the candidate trial; do not change the reported revision, edit the INF or pretend a subsystem match exists. A nonmatching or unresolved report is useful evidence.
4. If an owner-authorized driver trial is selected, acquire the original package using the pinned acquisition lock on a machine with adequate storage. Preserve SHA-256, publisher OS and license. Do not use a third-party repack. Future acquisition command:

   ```sh
   python3 -m drivers.windows fetch pro-server-17q4 /external/driver-cache
   python3 -m drivers.windows fetch enterprise-19q1-1 /external/driver-cache
   ```

   Choose the package corresponding to the actual captured revision and selected OS section. Extract using the trusted extractor and preserve original INF/catalog paths. Verify the relevant original catalog and INF membership on the actual intended Windows security policy; this17.Q4 example must use C0339267/U0339267 paths when qualifying Enterprise19.Q1.1:

   ```powershell
   .\windows\catalog-verify.ps1 -InfPath 'D:\original\Packages\Drivers\Display\WT6A_INF\C0319369.inf' -CatalogPath 'D:\original\Packages\Drivers\Display\WT6A_INF\c0319369.cat' -SignTool 'C:\trusted-sdk\signtool.exe' -OutputPath 'D:\evidence\fresh-catalog.json'
   ```

   Failure blocks a normal-security candidate trial. Do not disable Secure Boot, signature enforcement or memory integrity to turn it into a success. A historical PASS is not fresh target validation.
5. Driver installation is a separate, attended, explicitly authorized operator action using the unmodified signed package and normal Windows mechanisms. No VegaRevive command installs a driver. Publisher Server2016 support does not promise Windows10/11 suitability. Capture new intake and SetupAPI immediately after any authorized attempt. Copy an immutable log snapshot before offline parsing; if the source log is changing, repeat collection when quiescent.
6. Record separately: enumeration, matching row, actual selected INF/observed rank, install exit, current Device Manager status/problem code, service state, DXGI hardware adapter/LUID, dedicated VRAM, WDDM and display enumeration. Error codes are observations; the toolkit does not guess whether SMU, firmware or another subsystem caused failure.
7. Only after stock baseline admission, use existing device-bound collectors for D3D12 and DirectML. Example inventory call, using the actual approved collector digest:

   ```powershell
   .\windows\run-compute.ps1 -Executable 'D:\collectors\windows-compute.exe' -ExpectedSha256 'ACTUAL_64_HEX_DIGEST' -Probe inventory -OutputPath 'D:\evidence\dxgi.json'
   ```

   Select the MI25's observed hardware LUID for subsequent `-Probe d3d12` / `-Probe directml` runs. Keep software-fixture/WARP results classified as CPU evidence. Validate Vulkan and OpenCL separately using the existing numerical collectors. Successful startup, matching ID, signed package, DXGI enumeration and installation PASS cannot replace numerical GPU execution.
8. On driver-start failure, display loss, reset, compute error or thermal fault, stop workloads, preserve events/SetupAPI/intake and restore the prior known-good driver through ordinary Windows rollback/recovery procedures. Identify the exact newly installed `oemNN.inf` before removing an experimental package; never remove unrelated packages or force removal. Use the diagnostic display adapter or Windows recovery environment if necessary. Firmware remains unchanged. Re-run stock Linux regression before any cross-platform qualification claim.

## Reproduction and evidence categories

```sh
python3 -m unittest tests.test_phase9_windows tests.test_phase6_drivers tests.test_phase6_windows -v
pwsh -NoLogo -NoProfile -File tests/windows-phase9-smoke.ps1
```

Python tests exercise generated INF/log/HTML fixtures, retained package reports, exact revision/subsystem boundaries, selected OS sections, digest-bound prior signature observations, malformed input and incomplete logs. PowerShell smoke mocks CIM/PnP providers and logs; it validates intake, exact instance isolation, unknown properties and refusal to overwrite evidence. **Both are offline/synthetic evidence.** Actual Windows PnP providers, device initialization, MI25 graphics/compute, monitor routing and performance remain NOT_RUN.

For Catalog reproduction, download only the small official detail HTML URL listed in `phase9-research.json`, then run `catalog-detail`. A snapshot may be supplied from any source, so the parser's scope means the expected official layout, not authenticated origin; HTTPS provenance and response digest must be recorded independently. Do not infer a package signature from HTML. SetupAPI format references: [section format](https://learn.microsoft.com/en-us/windows-hardware/drivers/install/format-of-a-text-log-section), [section body](https://learn.microsoft.com/en-us/windows-hardware/drivers/install/format-of-a-text-log-section-body). OS metadata reference: [Win32_OperatingSystem](https://learn.microsoft.com/en-us/windows/win32/cimwin32prov/win32-operatingsystem).

## Recorded current-policy catalog result

Both Enterprise19.Q1.1 INF memberships and original catalog kernel-policy checks passed in [run47619448624](https://github.com/joryb/VegaRevive/actions/runs/47619448624), runner Microsoft Windows NT10.0.26100.0. Receipts are `benchmarks/phase9/windows-catalog-C0339267.json` and `windows-catalog-U0339267.json`, bound by SHA-256 in the research manifest. This is a runner security-policy observation, not Windows11 target installation, SYS initialization, WDDM or physical MI25 compute. The ranking labels it PRIOR_OBSERVATION_BOUND and grants no installation or hardware authority. Recheck the actual target policy before any separately authorized trial.
