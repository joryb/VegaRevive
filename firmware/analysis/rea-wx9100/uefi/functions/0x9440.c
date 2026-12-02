// rea decompile_all
// name: FUN_00009440
// address: 0x9440
// body: available
// range: 0x9440-0x94cc inclusive
// non_contiguous: false
// provider: Ghidra 12.2 (ghidra)
// analysis_profile: b722ba9b533187cab24b8570d037a38800b27dcb998dd0477927ae67009e267f
// limitations: The session serves operations only after Ghidra reports default auto-analysis complete; incomplete analysis does not expose partial results.; Ghidra Program checkpoint mode is disabled: closing discards metadata edits; original executable bytes are unchanged. For stock ELF/PE/Mach-O on Linux/macOS, set REA_GHIDRA_CHECKPOINT_DIR to a private absolute directory before starting REA (restart MCP after changing its startup environment).; Cancelling an active Ghidra request terminates its ephemeral database and discards session annotations. The selected target remains open; the next provider query imports the original artifact again.; Default-space addresses use lowercase 0x-prefixed hexadecimal; other address spaces use <percent-encoded-space>:0x<hex>.; This session uses Ghidra 12.2. The bridge is verified against 12.1.4; other 12.x (>=12.1) builds are accepted and the observed version is reported.; Pseudocode is Ghidra decompiler output, not original source and not text-equivalent to Hopper output.; External functions and functions without an analyzable body return null; other decompiler failures remain explicit.
// pseudocode: provider-specific; not original source


void FUN_00009440(undefined1 param_1,undefined1 param_2,undefined2 *param_3)

{
  longlong lVar1;
  byte bVar2;
  undefined2 local_18;
  undefined8 local_16;
  undefined2 local_e;
  
  bVar2 = 0x2b;
  local_18 = 0;
  local_16 = 0;
  local_e = 0;
  lVar1 = FUN_00007d78(0x2b);
  if (3 < *(byte *)(lVar1 + 3)) {
    local_16 = CONCAT17(param_1,(undefined7)local_16);
    if (param_3 != (undefined2 *)0x0) {
      local_18 = param_3[1];
      local_e = CONCAT11(local_e._1_1_,*(undefined1 *)(param_3 + 4));
      local_16 = CONCAT44(CONCAT22(local_16._6_2_,param_3[3]),CONCAT22(param_3[2],*param_3));
    }
    local_16._0_7_ = CONCAT16(param_2,(undefined6)local_16);
    FUN_00007dac((longlong)&local_18,bVar2);
  }
  return;
}

