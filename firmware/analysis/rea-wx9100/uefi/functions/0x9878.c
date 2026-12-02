// rea decompile_all
// name: FUN_00009878
// address: 0x9878
// body: available
// range: 0x9878-0x98dd inclusive
// non_contiguous: false
// provider: Ghidra 12.2 (ghidra)
// analysis_profile: b722ba9b533187cab24b8570d037a38800b27dcb998dd0477927ae67009e267f
// limitations: The session serves operations only after Ghidra reports default auto-analysis complete; incomplete analysis does not expose partial results.; Ghidra Program checkpoint mode is disabled: closing discards metadata edits; original executable bytes are unchanged. For stock ELF/PE/Mach-O on Linux/macOS, set REA_GHIDRA_CHECKPOINT_DIR to a private absolute directory before starting REA (restart MCP after changing its startup environment).; Cancelling an active Ghidra request terminates its ephemeral database and discards session annotations. The selected target remains open; the next provider query imports the original artifact again.; Default-space addresses use lowercase 0x-prefixed hexadecimal; other address spaces use <percent-encoded-space>:0x<hex>.; This session uses Ghidra 12.2. The bridge is verified against 12.1.4; other 12.x (>=12.1) builds are accepted and the observed version is reported.; Pseudocode is Ghidra decompiler output, not original source and not text-equivalent to Hopper output.; External functions and functions without an analyzable body return null; other decompiler failures remain explicit.
// pseudocode: provider-specific; not original source


undefined8 FUN_00009878(short param_1)

{
  undefined8 uVar1;
  
  if (param_1 == 0x211e) {
    return 0x2100;
  }
  if (param_1 == 0x221e) {
    return 0x2201;
  }
  if (param_1 == 0x2120) {
    return 0x2102;
  }
  if (param_1 == 0x2220) {
    return 0x2203;
  }
  if (param_1 == 0x2121) {
    return 0x2104;
  }
  if (param_1 == 0x2221) {
    return 0x2205;
  }
  uVar1 = 0xff;
  if (param_1 == 0x2125) {
    uVar1 = 6;
  }
  return uVar1;
}

