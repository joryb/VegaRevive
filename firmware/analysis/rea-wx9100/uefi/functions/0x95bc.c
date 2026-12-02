// rea decompile_all
// name: FUN_000095bc
// address: 0x95bc
// body: available
// range: 0x95bc-0x9689 inclusive
// non_contiguous: false
// provider: Ghidra 12.2 (ghidra)
// analysis_profile: b722ba9b533187cab24b8570d037a38800b27dcb998dd0477927ae67009e267f
// limitations: The session serves operations only after Ghidra reports default auto-analysis complete; incomplete analysis does not expose partial results.; Ghidra Program checkpoint mode is disabled: closing discards metadata edits; original executable bytes are unchanged. For stock ELF/PE/Mach-O on Linux/macOS, set REA_GHIDRA_CHECKPOINT_DIR to a private absolute directory before starting REA (restart MCP after changing its startup environment).; Cancelling an active Ghidra request terminates its ephemeral database and discards session annotations. The selected target remains open; the next provider query imports the original artifact again.; Default-space addresses use lowercase 0x-prefixed hexadecimal; other address spaces use <percent-encoded-space>:0x<hex>.; This session uses Ghidra 12.2. The bridge is verified against 12.1.4; other 12.x (>=12.1) builds are accepted and the observed version is reported.; Pseudocode is Ghidra decompiler output, not original source and not text-equivalent to Hopper output.; External functions and functions without an analyzable body return null; other decompiler failures remain explicit.
// pseudocode: provider-specific; not original source


void FUN_000095bc(byte param_1,longlong param_2)

{
  byte bVar1;
  uint5 uVar2;
  longlong lVar3;
  char local_18;
  undefined8 local_17;
  ushort local_f;
  undefined1 local_d;
  
  lVar3 = FUN_00007d78(0x4c);
  local_f = 0;
  local_d = 0;
  if (4 < *(byte *)(lVar3 + 3)) {
    bVar1 = *(byte *)(param_2 + 0x33c);
    if (bVar1 == 3) {
      local_18 = '\0';
    }
    else {
      if (bVar1 < 9) {
        return;
      }
      if (0xe < bVar1) {
        return;
      }
      local_18 = bVar1 - 8;
      if (local_18 == -1) {
        return;
      }
    }
    local_17 = (ulonglong)param_1;
    if (param_1 == 0xf) {
      local_17._0_2_ = CONCAT11(*(char *)(param_2 + 0x340),0xf);
      if (*(char *)(param_2 + 0x340) == '\0') {
        local_f = (ushort)(byte)((ulonglong)*(uint *)(param_2 + 0x354) / 0xa8c);
      }
      local_17._0_3_ = CONCAT12(*(undefined1 *)(param_2 + 0x341),(ushort)local_17);
      uVar2 = CONCAT23(*(undefined2 *)(param_2 + 0x300),(undefined3)local_17);
      local_17 = CONCAT17(*(undefined1 *)(param_2 + 0x342),(uint7)uVar2);
    }
    else if (param_1 == 0x10) {
      local_17._0_2_ = CONCAT11(*(undefined1 *)(param_2 + 0x348),0x10);
      local_17 = (ulonglong)(ushort)local_17;
    }
    FUN_00007dac((longlong)&local_18,4);
  }
  return;
}

