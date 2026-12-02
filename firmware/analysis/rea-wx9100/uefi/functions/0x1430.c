// rea decompile_all
// name: FUN_00001430
// address: 0x1430
// body: available
// range: 0x1430-0x14e1 inclusive
// non_contiguous: false
// provider: Ghidra 12.2 (ghidra)
// analysis_profile: b722ba9b533187cab24b8570d037a38800b27dcb998dd0477927ae67009e267f
// limitations: The session serves operations only after Ghidra reports default auto-analysis complete; incomplete analysis does not expose partial results.; Ghidra Program checkpoint mode is disabled: closing discards metadata edits; original executable bytes are unchanged. For stock ELF/PE/Mach-O on Linux/macOS, set REA_GHIDRA_CHECKPOINT_DIR to a private absolute directory before starting REA (restart MCP after changing its startup environment).; Cancelling an active Ghidra request terminates its ephemeral database and discards session annotations. The selected target remains open; the next provider query imports the original artifact again.; Default-space addresses use lowercase 0x-prefixed hexadecimal; other address spaces use <percent-encoded-space>:0x<hex>.; This session uses Ghidra 12.2. The bridge is verified against 12.1.4; other 12.x (>=12.1) builds are accepted and the observed version is reported.; Pseudocode is Ghidra decompiler output, not original source and not text-equivalent to Hopper output.; External functions and functions without an analyzable body return null; other decompiler failures remain explicit.
// pseudocode: provider-specific; not original source


undefined8 FUN_00001430(longlong param_1)

{
  undefined8 uVar1;
  
  if (DAT_00000b78 == param_1) {
    if (DAT_0000e7f8 == 0) {
      uVar1 = (**(code **)(DAT_0000e8c8 + 0x150))(param_1,0xc88,0xb58,0xc98,0xa60,0xc08,0xb88,0);
      if (DAT_0000049c != '\0') {
        uVar1 = (**(code **)(DAT_0000e8c8 + 0x150))(param_1,0xca8,0xa78,0);
      }
    }
    else {
      uVar1 = 0x800000000000000f;
    }
  }
  else {
    uVar1 = 0x8000000000000002;
  }
  return uVar1;
}

