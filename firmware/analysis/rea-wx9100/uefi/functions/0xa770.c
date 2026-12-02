// rea decompile_all
// name: FUN_0000a770
// address: 0xa770
// body: available
// range: 0xa770-0xa804 inclusive
// non_contiguous: false
// provider: Ghidra 12.2 (ghidra)
// analysis_profile: b722ba9b533187cab24b8570d037a38800b27dcb998dd0477927ae67009e267f
// limitations: The session serves operations only after Ghidra reports default auto-analysis complete; incomplete analysis does not expose partial results.; Ghidra Program checkpoint mode is disabled: closing discards metadata edits; original executable bytes are unchanged. For stock ELF/PE/Mach-O on Linux/macOS, set REA_GHIDRA_CHECKPOINT_DIR to a private absolute directory before starting REA (restart MCP after changing its startup environment).; Cancelling an active Ghidra request terminates its ephemeral database and discards session annotations. The selected target remains open; the next provider query imports the original artifact again.; Default-space addresses use lowercase 0x-prefixed hexadecimal; other address spaces use <percent-encoded-space>:0x<hex>.; This session uses Ghidra 12.2. The bridge is verified against 12.1.4; other 12.x (>=12.1) builds are accepted and the observed version is reported.; Pseudocode is Ghidra decompiler output, not original source and not text-equivalent to Hopper output.; External functions and functions without an analyzable body return null; other decompiler failures remain explicit.
// pseudocode: provider-specific; not original source


void FUN_0000a770(longlong param_1)

{
  byte bVar1;
  undefined1 local_res8;
  undefined2 local_res9;
  undefined1 local_resb;
  
  bVar1 = *(byte *)(param_1 + 0x34d);
  FUN_0000a808(param_1);
  local_res8 = *(undefined1 *)(param_1 + 0x2d5);
  local_resb = 0;
  local_res9 = 0;
  FUN_00007dac((longlong)&local_res8,0x23);
  local_res8 = *(undefined1 *)(param_1 + 0x2d4);
  local_resb = 0;
  local_res9 = 0;
  FUN_00007dac((longlong)&local_res8,0x2c);
  if ((bVar1 != 8) && ((bVar1 < 8 || (0xb < bVar1)))) {
    FUN_0000c064(bVar1,0,'\x03');
  }
  return;
}

