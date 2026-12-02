# AMD WX9100 option ROM decompilation

Input `AMD.WX9100.16384.180922.rom` (262,144 bytes). SHA-256 `2008f3ee301577348e030fe1d746b22a8a40cba35cc0439580aa64ea9de5837a`.

This directory retains the analysis exports. See the [project fixture instructions](../../../README.md) for recreating local firmware inputs and extracted binaries.

| Component | Output | Coverage |
| --- | --- | --- |
| x86-64 UEFI driver | [REA index](uefi/decompile-index.json) and `uefi/functions/` | 208 of 208 discovered functions exported by `rea_sbpf` with Ghidra 12.2. |
| 16-bit legacy BIOS | [Function index](legacy/functions.tsv) and `legacy/rom_*.c` | 175 discovered functions exported with headless Ghidra 12.2. Analysis was seeded at ROM offset `0x0003` with segment `0xc000`. This uses the real-mode importer directly because REA's raw `x86` mode selects 32-bit x86. |
| ATOMBIOS | [Command and data index](atombios/tables.tsv) and `atombios/command-*.txt` | 63 nonempty command tables disassembled. 20 data tables are indexed by offset, size and revision. |
| PSP directory type `0x23` | [REA index](psp-arm-zero/decompile-index.json) and `psp-arm-zero/functions/` | 21 of 22 functions exported at load address zero. The `0x07800000` load hypothesis produced [an alternate export](psp-arm/decompile-index.json) with 18 functions. Both imports failed to decompile the same function at payload offset `0x0efc`. Its [partial REA assembly](psp-arm/function-0x7800efc.asm) is saved. |
| Other PSP directory entries | [Extracted ranges](psp-directory.tsv) | Types `0x01` and `0x14` have the encryption flag set in their `$PS1` headers and remain opaque. The remaining entries are retained as extracted bytes. Code boundaries and format are unverified for the type `0x11` payload. |

The legacy PCI image spans ROM offsets `0x0` through `0xedff`. The UEFI image begins at `0xee00`. Its compressed PE/COFF stream begins at `0xee50` and was unpacked with `uefi-firmware` 1.17. The ATOMBIOS command listings use AtomDis commit `1292b9ea335c6c0455fed2a609614a71e9c2f63b`, built with the legacy data-structure dumpers stubbed out. PSP ranges come from the `$PSP` directory at `0x9b88` and cover all bytes other than `00` and `ff` beyond the end of the two PCI images. The two ARM bases are analysis assumptions informed by literals and dispatch-table targets in the extracted payload.

Function counts reflect each tool's static discovery. C files contain generated pseudocode. The ROM bytes and all indexed REA C files were checked against their SHA-256 digests.

Format references: [UEFI PCI option ROM layout](https://uefi.org/specs/UEFI/2.11/14_Protocols_PCI_Bus_Support.html), [AtomDis source](https://github.com/gpuhw/AtomDis/tree/1292b9ea335c6c0455fed2a609614a71e9c2f63b), [coreboot PSP directory format](https://doc.coreboot.org/soc/amd/psp_integration.html), [PS1 header parser](https://github.com/dayzerosec/AMD-SP-Loader/blob/main/psp_file.py).
