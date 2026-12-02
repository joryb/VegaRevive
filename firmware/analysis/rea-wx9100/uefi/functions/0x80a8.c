// rea decompile_all
// name: FUN_000080a8
// address: 0x80a8
// body: available
// range: 0x80a8-0x80f6 inclusive
// non_contiguous: false
// provider: Ghidra 12.2 (ghidra)
// analysis_profile: b722ba9b533187cab24b8570d037a38800b27dcb998dd0477927ae67009e267f
// limitations: The session serves operations only after Ghidra reports default auto-analysis complete; incomplete analysis does not expose partial results.; Ghidra Program checkpoint mode is disabled: closing discards metadata edits; original executable bytes are unchanged. For stock ELF/PE/Mach-O on Linux/macOS, set REA_GHIDRA_CHECKPOINT_DIR to a private absolute directory before starting REA (restart MCP after changing its startup environment).; Cancelling an active Ghidra request terminates its ephemeral database and discards session annotations. The selected target remains open; the next provider query imports the original artifact again.; Default-space addresses use lowercase 0x-prefixed hexadecimal; other address spaces use <percent-encoded-space>:0x<hex>.; This session uses Ghidra 12.2. The bridge is verified against 12.1.4; other 12.x (>=12.1) builds are accepted and the observed version is reported.; Pseudocode is Ghidra decompiler output, not original source and not text-equivalent to Hopper output.; External functions and functions without an analyzable body return null; other decompiler failures remain explicit.
// pseudocode: provider-specific; not original source


ulonglong FUN_000080a8(undefined8 param_1,undefined1 param_2)

{
  longlong lVar1;
  ulonglong uVar2;
  byte bVar3;
  undefined1 local_res18;
  undefined2 local_res19;
  undefined1 local_res1b;
  
  local_res18 = 0;
  bVar3 = 0x38;
  local_res19 = 0;
  local_res1b = 0;
  lVar1 = FUN_00007d78(0x38);
  if ((lVar1 == 0) || (*(char *)(lVar1 + 3) == '\x01')) {
    uVar2 = 0xffffffff;
  }
  else {
    local_res19._0_1_ = 2;
    local_res18 = param_2;
    FUN_00007dac((longlong)&local_res18,bVar3);
    uVar2 = (ulonglong)local_res19._1_1_;
  }
  return uVar2;
}

