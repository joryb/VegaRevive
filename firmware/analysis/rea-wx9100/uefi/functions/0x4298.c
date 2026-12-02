// rea decompile_all
// name: FUN_00004298
// address: 0x4298
// body: available
// range: 0x4298-0x4353 inclusive
// non_contiguous: false
// provider: Ghidra 12.2 (ghidra)
// analysis_profile: b722ba9b533187cab24b8570d037a38800b27dcb998dd0477927ae67009e267f
// limitations: The session serves operations only after Ghidra reports default auto-analysis complete; incomplete analysis does not expose partial results.; Ghidra Program checkpoint mode is disabled: closing discards metadata edits; original executable bytes are unchanged. For stock ELF/PE/Mach-O on Linux/macOS, set REA_GHIDRA_CHECKPOINT_DIR to a private absolute directory before starting REA (restart MCP after changing its startup environment).; Cancelling an active Ghidra request terminates its ephemeral database and discards session annotations. The selected target remains open; the next provider query imports the original artifact again.; Default-space addresses use lowercase 0x-prefixed hexadecimal; other address spaces use <percent-encoded-space>:0x<hex>.; This session uses Ghidra 12.2. The bridge is verified against 12.1.4; other 12.x (>=12.1) builds are accepted and the observed version is reported.; Pseudocode is Ghidra decompiler output, not original source and not text-equivalent to Hopper output.; External functions and functions without an analyzable body return null; other decompiler failures remain explicit.
// pseudocode: provider-specific; not original source


char * FUN_00004298(ushort param_1)

{
  ushort uVar1;
  longlong lVar2;
  longlong lVar3;
  
  lVar3 = *(longlong *)(DAT_0000e7e8 + 0x58);
  lVar2 = FUN_00007d44(0x16);
  if (*(byte *)(lVar2 + 3) < 4) {
    uVar1 = 0;
  }
  else {
    uVar1 = *(ushort *)(lVar2 + 4);
  }
  if ((param_1 & uVar1) != 0) {
    if (param_1 == 2) {
      return (char *)(lVar3 + 0x3ec);
    }
    if (param_1 == 8) {
      return (char *)(lVar3 + 0x7d8);
    }
    if (param_1 == 0x80) {
      return (char *)(lVar3 + 0x1788);
    }
    if (param_1 == 0x200) {
      return (char *)(FUN_00001f5c + lVar3 + 4);
    }
    if (param_1 == 0x400) {
      return (char *)(lVar3 + 0x234c);
    }
    if (param_1 == 0x800) {
      return (char *)(lVar3 + 0x2738);
    }
    if (param_1 == 0x40) {
      return "0123456789ABCDEF<null string>" + lVar3 + 0x14;
    }
  }
  return (char *)0x0;
}

