// rea decompile_all
// name: FUN_0000bb94
// address: 0xbb94
// body: available
// range: 0xbb94-0xbbe7 inclusive
// non_contiguous: false
// provider: Ghidra 12.2 (ghidra)
// analysis_profile: b722ba9b533187cab24b8570d037a38800b27dcb998dd0477927ae67009e267f
// limitations: The session serves operations only after Ghidra reports default auto-analysis complete; incomplete analysis does not expose partial results.; Ghidra Program checkpoint mode is disabled: closing discards metadata edits; original executable bytes are unchanged. For stock ELF/PE/Mach-O on Linux/macOS, set REA_GHIDRA_CHECKPOINT_DIR to a private absolute directory before starting REA (restart MCP after changing its startup environment).; Cancelling an active Ghidra request terminates its ephemeral database and discards session annotations. The selected target remains open; the next provider query imports the original artifact again.; Default-space addresses use lowercase 0x-prefixed hexadecimal; other address spaces use <percent-encoded-space>:0x<hex>.; This session uses Ghidra 12.2. The bridge is verified against 12.1.4; other 12.x (>=12.1) builds are accepted and the observed version is reported.; Pseudocode is Ghidra decompiler output, not original source and not text-equivalent to Hopper output.; External functions and functions without an analyzable body return null; other decompiler failures remain explicit.
// pseudocode: provider-specific; not original source


undefined1
FUN_0000bb94(undefined1 param_1,undefined1 param_2,undefined1 param_3,undefined1 param_4,
            undefined1 param_5,undefined8 param_6,undefined2 param_7)

{
  undefined1 local_18;
  undefined1 local_17;
  undefined3 uStack_16;
  undefined1 local_13;
  undefined1 uStack_12;
  undefined1 local_11;
  
  local_18 = 0x32;
  _local_13 = CONCAT11(param_2,param_3);
  _local_17 = CONCAT31(CONCAT12(param_4,param_7),param_5);
  local_11 = param_1;
  FUN_00007dac((longlong)&local_18,0x36);
  return local_17;
}

