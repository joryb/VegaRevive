# Firmware analysis

The 14-test baseline passed unchanged. Before editing, both inspections and
the comparison reproduced the Phase 1 JSON bytes. SHA-256 of the two ROMs
and the extracted EFI module also matched. New reports are versioned in
`firmware/analysis/phase2/`; Phase 1 evidence is retained.

Phase 2 decoded GfxInfo 2.2 resource maxima and register address fields,
plus 15 WX display record chains containing I²C, HPD, encoder capability,
GPIO pin control and bracket records. The bracket record has six connector
entries. The original nine path records include other display objects and
cannot be counted as nine physical connectors. The board's Mini DisplayPort
connector is reported by its owner. AUX, HPD routing and Linux display output
remain untested. The extracted x64 EFI PE contains the GOP protocol GUID at
PE file offset `0xc18`. This is a reference to the protocol, not proof of
POST output on an MI25. [UEFI GOP specification](https://uefi.org/specs/UEFI/2.11/12_Protocols_Console_Support.html#efi-graphics-output-protocol)

Both ASIC init listings were generated with the pinned Phase 1 AtomDis build.
The shared and different commands are inspectable. Byte differences,
including the PHY `b6` versus `36` at relative offset `0x30d`, remain
unqualified as patch targets. The MI25-only SMC DPM table revision 3.1 is
inventoried. Its body layout remains unknown. PSP Fletcher-32 is a directory
integrity check. Signing scope and the ATOM CRC coverage remain unknown.

The gfx9 driver reads both chip and user shader-array inactive masks when
enumerating compute units. GfxInfo maximum fields describe bounds. A changed
VBIOS field would not establish that a fused-off CU can execute.
Both images describe four shader engines and a maximum of 16 CUs per shader
array, with one shader array per engine. Active CU count is a runtime question.
[Pinned gfx9 source](https://github.com/torvalds/linux/blob/adc218676eef25575469234709c2d87185ca223a/drivers/gpu/drm/amd/amdgpu/gfx_v9_0.c)

- [Reports and byte offsets](../firmware/analysis/phase2/)
- [Phase 1 detailed comparison](../firmware/analysis/REPORT.md)
## Phase 3 evidence graph

Run `python3 -m firmware.knowledge` to reproduce the
[machine-readable graph](../firmware/analysis/phase3/firmware-graph.json).
It joins 553 function and command records from the saved ATOM, x86, x64
and ARM exports. Nodes carry ROM and payload digests, addresses, known
callers and callees, unresolved behavior and evidence paths. Decompiled
lexical call references are candidates. REA-resolved direct calls and
ATOM `CALL_TABLE` targets carry their own evidence. The two PSP ARM
address domains are alternative interpretations of one payload.

In the extracted WX9100 EFI image, REA located the GOP GUID at `0xc18`.
The x64 function at `0x22ac` loads that GUID at `0x24d6` and calls
`BootServices->InstallMultipleProtocolInterfaces` via offset `0x148`
at `0x24e6`. Nearby code references Device Path, PCI I/O and EDID
protocol GUIDs. The evidence supports conditional child display
protocol registration. The exact driver-binding predicate and AUX
transport remain unresolved. [REA call and instruction evidence](../firmware/analysis/phase3/rea-gop-evidence.json)

The extracted PE checksum verifies and one type 2 certificate record is
present. Signature trust and firmware acceptance remain unverified.
The unchanged donor EFI PCIR identity `1002:6861` differs from
`1002:6860` in the MI25 reference. Use
`python3 -m firmware.gop_validate WX_ROM --target MI_REFERENCE` with the
local optional EFI extractor. The [GOP compatibility report](../firmware/analysis/phase3/gop-compatibility.json)
records the structural result and outstanding dependencies.

In the WX9100 ATOM disassembly, ASIC init slot `0x00` calls slot `0x05`.
The latter loads `VRAM_Info.mc_phyinit` through ATOM data selector
`0x1c` and dispatches to slot `0x12`. Its indirect case tests
descriptor bit 24 and writes selector and value via ATOM operands
`0x15c88` and `0x15c89`. The two reference values in that row are
`0x0001b600` and `0x00013600`. The selector is zero and value bit 15
differs. The physical destination and bit meaning remain UNKNOWN.

### Runtime compute-unit enumeration

Vega 10's GfxInfo dimensions describe the shader layout. The pinned
AMDGPU driver selects each shader engine and array, combines the
hardware inactive mask from `CC_GC_SHADER_ARRAY_CONFIG` with the user
inactive mask from `GC_USER_SHADER_ARRAY_CONFIG`, and counts active bits
within the configured CU width. The DRM device-info query exports that
runtime count and bitmap. The user mask can add inactive bits to the
hardware mask. The reference ROM dimensions provide no evidence that
the D05133 has additional usable CUs or that a specific hardware mask
bit comes from an eFuse or strap. Record both DRM values on the physical
card for each firmware baseline. [GFX9 mask construction](https://github.com/torvalds/linux/blob/adc218676eef25575469234709c2d87185ca223a/drivers/gpu/drm/amd/amdgpu/gfx_v9_0.c#L7286-L7375), [DRM device query](https://github.com/torvalds/linux/blob/adc218676eef25575469234709c2d87185ca223a/drivers/gpu/drm/amd/amdgpu/amdgpu_kms.c#L867-L873)
