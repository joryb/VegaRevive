// rea decompile_all
// name: entry
// address: 0x14e4
// body: available
// range: 0x14e4-0x15c0 inclusive
// non_contiguous: false
// provider: Ghidra 12.2 (ghidra)
// analysis_profile: b722ba9b533187cab24b8570d037a38800b27dcb998dd0477927ae67009e267f
// limitations: The session serves operations only after Ghidra reports default auto-analysis complete; incomplete analysis does not expose partial results.; Ghidra Program checkpoint mode is disabled: closing discards metadata edits; original executable bytes are unchanged. For stock ELF/PE/Mach-O on Linux/macOS, set REA_GHIDRA_CHECKPOINT_DIR to a private absolute directory before starting REA (restart MCP after changing its startup environment).; Cancelling an active Ghidra request terminates its ephemeral database and discards session annotations. The selected target remains open; the next provider query imports the original artifact again.; Default-space addresses use lowercase 0x-prefixed hexadecimal; other address spaces use <percent-encoded-space>:0x<hex>.; This session uses Ghidra 12.2. The bridge is verified against 12.1.4; other 12.x (>=12.1) builds are accepted and the observed version is reported.; Pseudocode is Ghidra decompiler output, not original source and not text-equivalent to Hopper output.; External functions and functions without an analyzable body return null; other decompiler failures remain explicit.
// pseudocode: provider-specific; not original source


/* WARNING: Globals starting with '_' overlap smaller symbols at the same address */

void entry(undefined8 param_1,longlong param_2)

{
  longlong local_res8;
  undefined8 local_res10 [3];
  
  DAT_0000e8c8 = *(longlong *)(param_2 + 0x60);
  DAT_0000e8d0 = *(undefined8 *)(param_2 + 0x58);
  _DAT_0000e8b8 = param_1;
  DAT_0000e8c0 = param_2;
  (**(code **)(DAT_0000e8c8 + 0x98))(param_1,0xcb8,&local_res8);
  *(code **)(local_res8 + 0x58) = FUN_00001430;
  DAT_00000b78 = param_1;
  _DAT_00000b80 = param_1;
  local_res10[0] = param_1;
  (**(code **)(DAT_0000e8c8 + 0x148))(0xb80,0xc88,0xb58,0xc98,0xa60,0);
  (**(code **)(DAT_0000e8c8 + 0x148))(local_res10,0xc08,0xb88,0xca8,0xa78,0);
  return;
}

