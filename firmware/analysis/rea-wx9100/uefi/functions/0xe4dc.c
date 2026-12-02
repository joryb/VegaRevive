// rea decompile_all
// name: FUN_0000e4dc
// address: 0xe4dc
// body: available
// range: 0xe4dc-0xe5b1 inclusive
// non_contiguous: false
// provider: Ghidra 12.2 (ghidra)
// analysis_profile: b722ba9b533187cab24b8570d037a38800b27dcb998dd0477927ae67009e267f
// limitations: The session serves operations only after Ghidra reports default auto-analysis complete; incomplete analysis does not expose partial results.; Ghidra Program checkpoint mode is disabled: closing discards metadata edits; original executable bytes are unchanged. For stock ELF/PE/Mach-O on Linux/macOS, set REA_GHIDRA_CHECKPOINT_DIR to a private absolute directory before starting REA (restart MCP after changing its startup environment).; Cancelling an active Ghidra request terminates its ephemeral database and discards session annotations. The selected target remains open; the next provider query imports the original artifact again.; Default-space addresses use lowercase 0x-prefixed hexadecimal; other address spaces use <percent-encoded-space>:0x<hex>.; This session uses Ghidra 12.2. The bridge is verified against 12.1.4; other 12.x (>=12.1) builds are accepted and the observed version is reported.; Pseudocode is Ghidra decompiler output, not original source and not text-equivalent to Hopper output.; External functions and functions without an analyzable body return null; other decompiler failures remain explicit.
// pseudocode: provider-specific; not original source


undefined1 * FUN_0000e4dc(char *param_1,undefined1 *param_2)

{
  char *pcVar1;
  undefined1 *puVar2;
  char *pcVar3;
  ulonglong uVar4;
  
  puVar2 = (undefined1 *)0x0;
  if (param_2 == (undefined1 *)0x0) {
    pcVar3 = &DAT_0000142c;
    if (param_1 != (char *)0x0) {
      pcVar3 = param_1;
    }
    pcVar1 = FUN_0000e390(pcVar3);
    if (pcVar1 != (char *)0x0) {
      puVar2 = FUN_0000e320(4,(longlong)pcVar1,pcVar3);
    }
  }
  else {
    uVar4 = (ulonglong)*(ushort *)(param_2 + 2);
    pcVar3 = (char *)FUN_0000e2bc(4,uVar4 + 4);
    if (pcVar3 != (char *)0x0) {
      if (uVar4 != 0) {
        pcVar3 = FUN_0000e710(pcVar3,param_2,uVar4);
      }
      FUN_0000e710(pcVar3 + *(ushort *)(pcVar3 + 2),&DAT_0000142c,4);
      puVar2 = FUN_0000e3d8(param_1,pcVar3);
      (**(code **)(DAT_0000e8c8 + 0x48))(pcVar3);
    }
  }
  return puVar2;
}

