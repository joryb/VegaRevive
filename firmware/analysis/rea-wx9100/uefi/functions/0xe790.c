// rea decompile_all
// name: FUN_0000e790
// address: 0xe790
// body: available
// range: 0xe790-0xe7d5 inclusive
// non_contiguous: false
// provider: Ghidra 12.2 (ghidra)
// analysis_profile: b722ba9b533187cab24b8570d037a38800b27dcb998dd0477927ae67009e267f
// limitations: The session serves operations only after Ghidra reports default auto-analysis complete; incomplete analysis does not expose partial results.; Ghidra Program checkpoint mode is disabled: closing discards metadata edits; original executable bytes are unchanged. For stock ELF/PE/Mach-O on Linux/macOS, set REA_GHIDRA_CHECKPOINT_DIR to a private absolute directory before starting REA (restart MCP after changing its startup environment).; Cancelling an active Ghidra request terminates its ephemeral database and discards session annotations. The selected target remains open; the next provider query imports the original artifact again.; Default-space addresses use lowercase 0x-prefixed hexadecimal; other address spaces use <percent-encoded-space>:0x<hex>.; This session uses Ghidra 12.2. The bridge is verified against 12.1.4; other 12.x (>=12.1) builds are accepted and the observed version is reported.; Pseudocode is Ghidra decompiler output, not original source and not text-equivalent to Hopper output.; External functions and functions without an analyzable body return null; other decompiler failures remain explicit.
// pseudocode: provider-specific; not original source


undefined4 * FUN_0000e790(undefined4 *param_1,undefined4 *param_2,ulonglong param_3)

{
  ulonglong uVar1;
  undefined4 *puVar2;
  undefined4 *puVar3;
  ulonglong uVar4;
  byte bVar5;
  
  bVar5 = 0;
  if ((param_2 != param_1) && (param_3 != 0)) {
    puVar2 = (undefined4 *)((param_3 - 1) + (longlong)param_2);
    if ((param_2 < param_1) && (param_1 <= puVar2)) {
      puVar3 = (undefined4 *)((param_3 - 1) + (longlong)param_1);
      bVar5 = 1;
      uVar4 = param_3;
    }
    else {
      uVar4 = param_3 & 3;
      puVar2 = param_2;
      puVar3 = param_1;
      for (uVar1 = param_3 >> 2; uVar1 != 0; uVar1 = uVar1 - 1) {
        *puVar3 = *puVar2;
        puVar2 = puVar2 + 1;
        puVar3 = puVar3 + 1;
      }
    }
    for (; uVar4 != 0; uVar4 = uVar4 - 1) {
      *(undefined1 *)puVar3 = *(undefined1 *)puVar2;
      puVar2 = (undefined4 *)((longlong)puVar2 + (ulonglong)bVar5 * -2 + 1);
      puVar3 = (undefined4 *)((longlong)puVar3 + (ulonglong)bVar5 * -2 + 1);
    }
  }
  return param_1;
}

