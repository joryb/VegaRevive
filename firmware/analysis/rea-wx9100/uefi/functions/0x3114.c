// rea decompile_all
// name: FUN_00003114
// address: 0x3114
// body: available
// range: 0x3114-0x31c4 inclusive
// non_contiguous: false
// provider: Ghidra 12.2 (ghidra)
// analysis_profile: b722ba9b533187cab24b8570d037a38800b27dcb998dd0477927ae67009e267f
// limitations: The session serves operations only after Ghidra reports default auto-analysis complete; incomplete analysis does not expose partial results.; Ghidra Program checkpoint mode is disabled: closing discards metadata edits; original executable bytes are unchanged. For stock ELF/PE/Mach-O on Linux/macOS, set REA_GHIDRA_CHECKPOINT_DIR to a private absolute directory before starting REA (restart MCP after changing its startup environment).; Cancelling an active Ghidra request terminates its ephemeral database and discards session annotations. The selected target remains open; the next provider query imports the original artifact again.; Default-space addresses use lowercase 0x-prefixed hexadecimal; other address spaces use <percent-encoded-space>:0x<hex>.; This session uses Ghidra 12.2. The bridge is verified against 12.1.4; other 12.x (>=12.1) builds are accepted and the observed version is reported.; Pseudocode is Ghidra decompiler output, not original source and not text-equivalent to Hopper output.; External functions and functions without an analyzable body return null; other decompiler failures remain explicit.
// pseudocode: provider-specific; not original source


undefined8 FUN_00003114(longlong param_1,uint *param_2,uint *param_3)

{
  uint uVar1;
  longlong in_RAX;
  ushort uVar2;
  uint uVar3;
  
  uVar3 = 0;
  *param_3 = 0;
  if (param_2 != (uint *)0x0) {
    if (*(ushort *)((longlong)param_2 + 2) < 8) {
      uVar2 = 0;
    }
    else {
      uVar2 = *(ushort *)((longlong)param_2 + 2) - 4;
    }
    for (; in_RAX = 0xfffc, uVar2 != 0; uVar2 = uVar2 - 4) {
      param_2 = param_2 + 1;
      uVar1 = *param_2;
      in_RAX = FUN_000027fc(uVar1,param_1);
      if (in_RAX == 0) {
        return 0;
      }
      *(uint *)(in_RAX + 0xc) = uVar1;
      uVar3 = uVar3 | *(ushort *)(in_RAX + 0x74);
      if (uVar2 < 4) break;
    }
    *param_3 = uVar3;
  }
  return CONCAT71((int7)((ulonglong)in_RAX >> 8),1);
}

