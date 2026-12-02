// rea decompile_all
// name: FUN_00008288
// address: 0x8288
// body: available
// range: 0x8288-0x8316 inclusive
// non_contiguous: false
// provider: Ghidra 12.2 (ghidra)
// analysis_profile: b722ba9b533187cab24b8570d037a38800b27dcb998dd0477927ae67009e267f
// limitations: The session serves operations only after Ghidra reports default auto-analysis complete; incomplete analysis does not expose partial results.; Ghidra Program checkpoint mode is disabled: closing discards metadata edits; original executable bytes are unchanged. For stock ELF/PE/Mach-O on Linux/macOS, set REA_GHIDRA_CHECKPOINT_DIR to a private absolute directory before starting REA (restart MCP after changing its startup environment).; Cancelling an active Ghidra request terminates its ephemeral database and discards session annotations. The selected target remains open; the next provider query imports the original artifact again.; Default-space addresses use lowercase 0x-prefixed hexadecimal; other address spaces use <percent-encoded-space>:0x<hex>.; This session uses Ghidra 12.2. The bridge is verified against 12.1.4; other 12.x (>=12.1) builds are accepted and the observed version is reported.; Pseudocode is Ghidra decompiler output, not original source and not text-equivalent to Hopper output.; External functions and functions without an analyzable body return null; other decompiler failures remain explicit.
// pseudocode: provider-specific; not original source


ulonglong FUN_00008288(void)

{
  longlong lVar1;
  ulonglong uVar2;
  uint uVar3;
  uint local_res8 [8];
  
  lVar1 = FUN_00007d44(0xe);
  if ((lVar1 == 0) ||
     (((*(byte *)(lVar1 + 2) == 2 && (*(byte *)(lVar1 + 3) < 2)) || (*(byte *)(lVar1 + 2) < 2)))) {
    uVar3 = 100;
  }
  else {
    uVar3 = *(uint *)(lVar1 + 0x28) / 100;
  }
  if ((((lVar1 == 0) || ((*(byte *)(lVar1 + 2) == 2 && (*(byte *)(lVar1 + 3) < 2)))) ||
      (*(byte *)(lVar1 + 2) < 2)) || (*(short *)(lVar1 + 0x24) == 0)) {
    uVar2 = 0;
  }
  else {
    FUN_00006dbc(*(longlong *)(DAT_0000e7e8 + 0x50),(uint)*(ushort *)(lVar1 + 0x24),local_res8);
    uVar2 = (ulonglong)local_res8[0] / (ulonglong)uVar3;
  }
  return uVar2;
}

