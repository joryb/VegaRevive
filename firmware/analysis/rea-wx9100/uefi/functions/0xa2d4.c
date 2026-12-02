// rea decompile_all
// name: FUN_0000a2d4
// address: 0xa2d4
// body: available
// range: 0xa2d4-0xa34e inclusive
// non_contiguous: false
// provider: Ghidra 12.2 (ghidra)
// analysis_profile: b722ba9b533187cab24b8570d037a38800b27dcb998dd0477927ae67009e267f
// limitations: The session serves operations only after Ghidra reports default auto-analysis complete; incomplete analysis does not expose partial results.; Ghidra Program checkpoint mode is disabled: closing discards metadata edits; original executable bytes are unchanged. For stock ELF/PE/Mach-O on Linux/macOS, set REA_GHIDRA_CHECKPOINT_DIR to a private absolute directory before starting REA (restart MCP after changing its startup environment).; Cancelling an active Ghidra request terminates its ephemeral database and discards session annotations. The selected target remains open; the next provider query imports the original artifact again.; Default-space addresses use lowercase 0x-prefixed hexadecimal; other address spaces use <percent-encoded-space>:0x<hex>.; This session uses Ghidra 12.2. The bridge is verified against 12.1.4; other 12.x (>=12.1) builds are accepted and the observed version is reported.; Pseudocode is Ghidra decompiler output, not original source and not text-equivalent to Hopper output.; External functions and functions without an analyzable body return null; other decompiler failures remain explicit.
// pseudocode: provider-specific; not original source


undefined8 FUN_0000a2d4(int *param_1,char param_2)

{
  undefined8 uVar1;
  int local_18;
  int local_14;
  undefined4 local_10;
  int local_c;
  
  local_18 = (-*param_1 & 3U) + *param_1;
  local_14 = param_1[2];
  local_10 = (uint)CONCAT12((char)param_1[3],(ushort)*(byte *)(param_1 + 1));
  local_c = (-param_1[4] & 3U) + (param_1[4] & 0x3ffffffU);
  if (param_2 == '\0') {
    local_c = local_c + -0x30000000;
  }
  else {
    local_c = local_c + 0x40000000;
  }
  uVar1 = FUN_00007dac((longlong)&local_18,0x35);
  return CONCAT71((int7)((ulonglong)uVar1 >> 8),1);
}

