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
connector is reported by its owner. Physical AUX and HPD routing, Linux
display output and MI25 POST remain untested. The extracted x64 EFI PE
contains the GOP protocol GUID at PE file offset `0xc18`.
[UEFI GOP specification](https://uefi.org/specs/UEFI/2.11/12_Protocols_Console_Support.html#efi-graphics-output-protocol)

Both ASIC init listings were generated with the pinned Phase 1 AtomDis build.
The shared and different commands are inspectable. Byte differences,
including the PHY `b6` versus `36` at relative offset `0x30d`, remain
unqualified as patch targets. Phase 3 correlates the MI25-only SMC DPM
3.1 body with pinned structures. PSP Fletcher-32 is a directory integrity
check. Signing scope and the ATOM CRC coverage remain unknown.
[SMC DPM findings](SMC_DPM.md)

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
protocol registration. [REA call and instruction evidence](../firmware/analysis/phase3/rea-gop-evidence.json)

The extracted PE checksum verifies and one type 2 certificate record is
present. Signature trust and firmware acceptance remain unverified.
The unchanged donor EFI PCIR identity `1002:6861` differs from
`1002:6860` in the MI25 reference. Use
`python3 -m firmware.gop_validate WX_ROM --target MI_REFERENCE` with the
local optional EFI extractor. The [GOP compatibility report](../firmware/analysis/phase3/gop-compatibility.json)
records the structural result and outstanding dependencies.

### GOP driver binding and EDID transport

The WX9100 EFI entry installs DriverBinding at `0x157c` using the
GUID at `0xc88` and the callback table at `0xb58`. The table places
`Supported` at `0x15c4`, `Start` at `0x1828`, and `Stop` at
`0x1e24`. `Supported` opens PCI I/O, reads the PCI configuration
header, and checks the controller's ROM. The family test at `0x51a0`
uses the range table at `0x9f8`. Both `1002:6860` and `1002:6861`
fall in the inclusive `0x6860–0x687f` range and resolve to family
`0x10,0x01`. This internal family result is separate from platform
selection of the EFI PCI option-ROM image. [REA binding and transport evidence](../firmware/analysis/phase3/rea-gop-followup.json) · [EDK II DriverBinding ABI](https://github.com/tianocore/edk2/blob/46548b1adac82211d8d11da12dd914f41e7aa775/MdePkg/Include/Protocol/DriverBinding.h) · [EDK II PCI I/O ABI](https://github.com/tianocore/edk2/blob/46548b1adac82211d8d11da12dd914f41e7aa775/MdePkg/Include/Protocol/PciIo.h)

The ordinary `Supported` ROM branch blocks an ATOM `DisplayObjectInfo`
at content revision 4 or newer when the `supporteddevices` field is
zero. The MI25 community ROM has revision 1.4, zero supported devices
and zero paths. The WX reference has revision 1.4, mask `0x0ec8` and
nine paths. An alternate branch reads a ROM pointer at `0xe7e0`, which
is initially zero in the extracted PE. Its runtime availability is
unknown. The machine-readable result records this specific display
gate separately from overall platform eligibility. [Graph and per-ROM checks](../firmware/analysis/phase3/firmware-graph.json) · [Pinned ATOM layout](https://github.com/torvalds/linux/blob/adc218676eef25575469234709c2d87185ca223a/drivers/gpu/drm/amd/include/atomfirmware.h#L1035-L1042)

During display initialization, `0x28a8` calls the EDID selector with
mode 1, which permits refresh. Child publication at `0x22ac` calls the
same selector with mode 0 and copies a cached 128-byte base block only
when its valid bit is set. The refresh path at `0x5474` checks the
standard EDID header and the eight-bit checksum through `0x56e0`. Its
transfer helper at `0xa8dc` selects one of two ATOM commands.

| Transport | EFI wrapper | ATOM slot | WX9100 ROM offset | MI25 ROM offset | DCE dword operand |
| --- | --- | --- | --- | --- | --- |
| DDC through hardware I²C | `0xbb94` | `0x36` | `0xc9f8` | `0xcd1e` | `0x4a64` (`GENERIC_I2C_CONTROL`) |
| DisplayPort AUX | `0xbbe8` | `0x4e` | `0xe2fc` | `0xe5da` | `0x4c26` (`DP_AUX0_AUX_CONTROL` before the selected channel offset) |

The two command bodies have matching SHA-256 digests between reference
ROMs. Vega 10 DCE base segment 2 is `0x34c0`, which correlates the
command operands with the pinned DCE register definitions. The AUX
command loads a register-block offset per channel. The board's physical
AUX and HPD routes, active connector assignment and link training still
require an actual D05133 and a monitor. [DCE base segments](https://github.com/torvalds/linux/blob/adc218676eef25575469234709c2d87185ca223a/drivers/gpu/drm/amd/include/vega10_ip_offset.h) · [DCE register offsets](https://github.com/torvalds/linux/blob/adc218676eef25575469234709c2d87185ca223a/drivers/gpu/drm/amd/include/asic_reg/dce/dce_12_0_offset.h)

### UMC PHY initialization difference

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
