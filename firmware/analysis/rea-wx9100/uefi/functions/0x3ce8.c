// rea decompile_all
// name: FUN_00003ce8
// address: 0x3ce8
// body: available
// range: 0x3ce8-0x3dab inclusive
// non_contiguous: false
// provider: Ghidra 12.2 (ghidra)
// analysis_profile: b722ba9b533187cab24b8570d037a38800b27dcb998dd0477927ae67009e267f
// limitations: The session serves operations only after Ghidra reports default auto-analysis complete; incomplete analysis does not expose partial results.; Ghidra Program checkpoint mode is disabled: closing discards metadata edits; original executable bytes are unchanged. For stock ELF/PE/Mach-O on Linux/macOS, set REA_GHIDRA_CHECKPOINT_DIR to a private absolute directory before starting REA (restart MCP after changing its startup environment).; Cancelling an active Ghidra request terminates its ephemeral database and discards session annotations. The selected target remains open; the next provider query imports the original artifact again.; Default-space addresses use lowercase 0x-prefixed hexadecimal; other address spaces use <percent-encoded-space>:0x<hex>.; This session uses Ghidra 12.2. The bridge is verified against 12.1.4; other 12.x (>=12.1) builds are accepted and the observed version is reported.; Pseudocode is Ghidra decompiler output, not original source and not text-equivalent to Hopper output.; External functions and functions without an analyzable body return null; other decompiler failures remain explicit.
// pseudocode: provider-specific; not original source


/* WARNING: Enum "SectionFlags": Some values do not have unique names */

undefined8 FUN_00003ce8(longlong param_1)

{
  ushort uVar1;
  undefined2 uVar2;
  ushort uVar3;
  dword *pdVar4;
  dword *pdVar5;
  ushort uVar6;
  
  uVar1 = *(ushort *)(param_1 + 0x14);
  pdVar4 = (dword *)FUN_00004354((char *)0x0);
  while( true ) {
    if (pdVar4 == (dword *)0x0) {
      return 0;
    }
    uVar6 = *(ushort *)(pdVar4 + 5);
    pdVar5 = pdVar4;
    if (uVar6 == uVar1) break;
    uVar2 = (short)pdVar4[3] & 0xff;
    if ((((uVar2 == 2) || (uVar2 == 4)) || (uVar3 = *(ushort *)(param_1 + 0xc) & 0xff, uVar3 == 2))
       || (uVar3 == 4)) {
      if ((uVar6 & 0x700) == 0x100) {
        pdVar5 = &IMAGE_SECTION_HEADER_000001e8.PointerToRelocations;
        uVar6 = uVar6 & 0xfaff | 0x200;
      }
      else {
        pdVar5 = (dword *)0xf9ff;
        uVar6 = uVar6 & 63999 | 0x100;
      }
      if (uVar6 == uVar1) break;
    }
    pdVar4 = (dword *)FUN_00004354((char *)pdVar4);
  }
  return CONCAT71((int7)((ulonglong)pdVar5 >> 8),1);
}

