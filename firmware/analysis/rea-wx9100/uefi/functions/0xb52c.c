// rea decompile_all
// name: FUN_0000b52c
// address: 0xb52c
// body: available
// range: 0xb52c-0xb574 inclusive
// non_contiguous: false
// provider: Ghidra 12.2 (ghidra)
// analysis_profile: b722ba9b533187cab24b8570d037a38800b27dcb998dd0477927ae67009e267f
// limitations: The session serves operations only after Ghidra reports default auto-analysis complete; incomplete analysis does not expose partial results.; Ghidra Program checkpoint mode is disabled: closing discards metadata edits; original executable bytes are unchanged. For stock ELF/PE/Mach-O on Linux/macOS, set REA_GHIDRA_CHECKPOINT_DIR to a private absolute directory before starting REA (restart MCP after changing its startup environment).; Cancelling an active Ghidra request terminates its ephemeral database and discards session annotations. The selected target remains open; the next provider query imports the original artifact again.; Default-space addresses use lowercase 0x-prefixed hexadecimal; other address spaces use <percent-encoded-space>:0x<hex>.; This session uses Ghidra 12.2. The bridge is verified against 12.1.4; other 12.x (>=12.1) builds are accepted and the observed version is reported.; Pseudocode is Ghidra decompiler output, not original source and not text-equivalent to Hopper output.; External functions and functions without an analyzable body return null; other decompiler failures remain explicit.
// pseudocode: provider-specific; not original source


void FUN_0000b52c(undefined1 param_1,longlong param_2)

{
  undefined1 local_res8 [8];
  undefined1 local_res10 [24];
  
  *(undefined1 *)(param_2 + 0x3b6) = param_1;
  local_res10[0] = 0;
  local_res8[0] = param_1;
  FUN_0000bbe8(*(undefined1 *)(param_2 + 0x10),*(char *)(param_2 + 0x11),0x50800102,
               (longlong)local_res8,0,local_res10,10);
  return;
}

