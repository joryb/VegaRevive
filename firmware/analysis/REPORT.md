# VegaRevive Phase 1 ROM analysis
See the [physical MI25 and WX 9100 comparison](mi25-cu/README.md) for the observed compute-unit masks and offline simulation.


The WX 9100 ROM and the community MI25 ROM share many Vega 10 tables, but
they have distinct board configuration, ASIC initialization code and PCI
image layout. This comparison does not establish a compute benefit from
cross-flashing. Stock MI25 firmware is the baseline for runtime tests.

| Finding | WX 9100 supplied image | Community MI25 SPI sample |
| --- | --- | --- |
| File length | 262,144 bytes | 1,048,576 bytes |
| PCI vendor and device | `1002:6861` on both images | `1002:6860` |
| ATOM subsystem vendor and device | `1002:0c1e` | `1002:0c35` |
| Config string | `D0510100.110` | `D0513500.Q3D` |
| PCI image chain | Legacy `0x0–0xedff`, EFI `0xee00–0x197ff` | Legacy `0x0–0xfbff` |
| ATOM data and command tables | 20 and 63 | 21 and 66 |
| Display paths configured | 9 | 0 |
| PowerTune socket field | 170 W | 110 W |
| Fan parameters | `0x02` | `0x80`, the no-fan flag in the Vega10 header |
| Boot clocks in FirmwareInfo | SCLK 852 MHz, MCLK 945 MHz | SCLK 852 MHz, MCLK 945 MHz |
| PowerPlay GFXCLK levels | 852, 991, 1138, 1269, 1348, 1399, 1440, 1500 MHz | 300, 560, 775, 991, 1138, 1269, 1350, 1500 MHz |
| Memory module record | 16,384 MB, HBM2, 16 channels, `KHA883901B_CL17_WL6` | Byte-identical |
| Legacy sum8 and PSP directory Fletcher-32 | PASS, PSP `0xe84c6d89` | PASS, PSP `0x402ba020` |

These clock and power values are table values. For example, the common boot
SCLK and the lowest PowerPlay GFXCLK entry are separate fields. The power
fields do not measure draw or establish safe limits. Each ROM has software
shutdown set to 91°C, HBM limit 95°C and hotspot limit 105°C. The VR SoC field
differs, 100°C versus 111°C. The PCIe PowerPlay records match, including
generation code 2 and lane-width value 16. They do not observe link training,
negotiated speed, BAR placement, reset behavior or platform compatibility.

The per-offset binary comparison finds 105,863 equal and 156,281 differing
bytes in the common length and 786,432 bytes beyond the end of the WX image.
The structural comparison groups PCI images, ATOM tables and PSP entries by
identity. Of 114 catalog entries, 7 are identical at the same offset,
70 are identical at different offsets, 20 are modified, 1 is present only in
WX and 16 only in the MI25 reference. These groups can overlap in file space.
The two ASIC initialization tables are 377 and 368 bytes and differ. Their
hardware effects remain unvalidated. The 32-byte UMC info table and referenced
type-`0x11` region are byte-identical.

The VRAM info tables differ by one byte at table-relative `0x30d`.
The WX byte at ROM offset `0x9907` is `b6`. The MI25 byte at `0x9777`
is `36`. It falls in the PHY initialization region. The module, memory
adjust and memory-clock patch regions match by SHA-256. The meaning of the
changed bit and any effect on timing or training remain unknown. UMC register
addresses and payload words are available as raw encodings. There is no
claim that they establish CL, tRCD, tRP, chip binning or safe voltage.

## Executables and protection

The WX EFI image is a compressed x86-64 EFI boot-service driver. Its extracted
PE/COFF hash is `e941ec7b857c6b4581223a916375425bd306a60094f322501cc57756ad540100`.
The parser reproduced the previously extracted EFI executable byte for byte.
The existing REA export covers 208 UEFI functions, and the prior Ghidra and
ATOMBIOS outputs cover 175 legacy functions and 63 command listings. The
EFI image and display paths matter for pre-OS graphics. Whether an EFI
driver changes host POST behavior is a separate bench question. Its absence
in the MI25 sample does not imply a missing Linux compute feature.

The ATOM header locates an 11-entry PSP directory in WX and a 23-entry
directory in MI25. Selected payload headers expose signed and encrypted
flags. Both directories pass the published checksum algorithm.
The signed byte ranges, trust keys, signature verification and hardware
acceptance rules remain unverified. The ATOM CRC pointer is inventoried.
Its algorithm and coverage are unknown for these revisions. There is no
approved firmware write policy.

## Provenance and coverage

The right-hand image is a community-posted SPI dump from 536k, dated
2023-08-08. The download archive and extracted image were verified against
pinned hashes. Local PCI, ATOM, PowerTune, legacy checksum and PSP checksum
fields corroborate the reported MI25 110 W configuration. Factory origin,
board applicability and redistribution rights remain unverified. AMD's
public MI25 support page was checked. A vendor-authenticated original ROM
was not established there. See the reference manifest for exact URLs and
hashes.

Decoders use the packed Linux v6.12 AMDGPU definitions and matching driver
revision branches. Numeric keys remain raw where units, register meanings
or physical effects are unverified. Partial table decoders retain the
undecoded spans in the JSON. Display paths, not the complete record chain,
are decoded. ASIC init is inventoried with the existing WX command listing.
The MI25 ASIC command semantics and opaque PSP/CRC regions remain pending.
No firmware electrical or performance behavior was measured.

- [WX JSON](wx9100.json) · [MI25 JSON](mi25-community.json) · [Structural and binary comparison](wx9100-vs-mi25.json)
- [WX extraction manifest](wx9100-extraction-manifest.json) · [Existing REA/Ghidra results](rea-wx9100/README.md)
- [Community dump post](https://forum.level1techs.com/t/mi25-stable-diffusions-100-hidden-beast/194172/229) · [Reference provenance](../reference/SOURCES.json) · [AMD MI25 support](https://www.amd.com/en/support/downloads/drivers.html/accelerators/instinct/instinct-mi-series/instinct-mi25.html)
- [Pinned AMDGPU layouts](https://github.com/torvalds/linux/blob/adc218676eef25575469234709c2d87185ca223a/drivers/gpu/drm/amd/include/atomfirmware.h) · [Vega10 PowerPlay driver](https://github.com/torvalds/linux/blob/adc218676eef25575469234709c2d87185ca223a/drivers/gpu/drm/amd/pm/powerplay/hwmgr/vega10_processpptables.c)
