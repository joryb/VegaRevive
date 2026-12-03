# Windows driver analysis

Two publisher packages were downloaded and inspected offline. The original
archives and extracted binaries remain outside Git. The JSON reports retain
the package SHA-256, INF driver dates and versions, matching model lines,
OS decorations, services, catalog inventory and selected PE metadata.

| Candidate | Actual INF DriverVer | Relevant observed ID |
| --- | --- | --- |
| PRO Edition 26.Q1 pre-RDNA | 12/11/2025, 31.0.21924.61 | WX9100 1002:6861 with REV_00 |
| Azure NVv4 MI25 MR5 | 07/24/2026, 31.0.21018.26033 | MI25 MxGPU 1002:686C with REV_00 |

Neither inspected INF set contains native 1002:6860. The PRO package
includes a Wx9100 selection rule. The Azure driver is distributed for a
guest with a distinct MxGPU ID. Publisher support for that virtual machine
does not establish bare-metal 6860 initialization. The physical card's
actual IDs, Device Manager error and Windows SetupAPI ranking remain
BLOCKED. Server packages, consumer Vega variants and Windows Update Catalog
packages remain NOT_RUN.
[PRO package report](../benchmarks/phase5b/pro-vega-analysis.json) · [Azure package report](../benchmarks/phase5b/azure-mi25-analysis.json) · [AMD release](https://www.amd.com/en/resources/support-articles/release-notes/RN-PRO-WIN-26-Q1.html) · [Microsoft guest driver distribution](https://learn.microsoft.com/en-us/azure/virtual-machines/windows/n-series-amd-driver-setup)

```sh
python3 -m drivers.windows fetch pro-vega /path/to/cache
python3 -m drivers.windows fetch azure-mi25 /path/to/cache
python3 -m drivers.windows --extractor /absolute/path/to/7z inspect PACKAGE.exe
python3 -m drivers.windows inspect PACKAGE.zip
python3 -m drivers.windows match PACKAGE_DIRECTORY 'PCI\VEN_1002&DEV_6860&REV_00'
python3 -m drivers.windows compare PACKAGE_A PACKAGE_B
python3 -m drivers.windows report
```

EXE/CAB analysis requires a trusted external 7z executable. The research
used Ubuntu package 7zip 23.01+dfsg-11, SHA-256
`0f79450d81e64326a862a8645ae1613890e486115101e51e41ca07d929388d87`.
Only selected analysis files are extracted. ZIP extraction rejects unsafe
paths and links, and the external extractor is preceded by a bounded
member inventory. Inputs have count and size limits.

INF matching parses Manufacturer-referenced model sections and retains
their architecture/OS restrictions. It recognizes ID components, including
subsystem and revision requirements. Actual OS ranking, install-section
execution, localized INF strings and WDDM/API functionality require
Windows. PE inspection reports certificate ranges and digests. Catalog
trust remains NOT_RUN.

REA's PKCS#7 decoder rejected the Azure kernel binary at its fixed ASN.1
depth limit. OpenSSL extracted the AMD subject and Sectigo certificate
chain metadata. Certificate presence and subject inspection establish no
Windows trust or revocation result.
[Certificate evidence and tool limitation](../benchmarks/phase5b/azure-certificate.json)

Changing an INF invalidates its catalog binding. A modified package needs
a newly trusted signature through the applicable Windows signing process.
The tools preserve original packages and perform no security-policy changes.
[Microsoft catalog/signature rules](https://learn.microsoft.com/en-us/windows-hardware/drivers/install/catalog-files)

An exact native hardware-ID search of the Microsoft Update Catalog
returned no results during this session. This is an index observation,
not evidence that every legacy signed package lacks the device.
[Query and response digest](../benchmarks/phase5b/catalog-search.json)
