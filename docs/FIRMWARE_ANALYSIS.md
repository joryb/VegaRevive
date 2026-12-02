# Phase 2 firmware analysis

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
