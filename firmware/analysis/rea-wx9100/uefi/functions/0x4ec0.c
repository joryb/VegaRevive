// rea decompile_all
// name: FUN_00004ec0
// address: 0x4ec0
// body: available
// range: 0x4ec0-0x4f6a inclusive
// non_contiguous: false
// provider: Ghidra 12.2 (ghidra)
// analysis_profile: b722ba9b533187cab24b8570d037a38800b27dcb998dd0477927ae67009e267f
// limitations: The session serves operations only after Ghidra reports default auto-analysis complete; incomplete analysis does not expose partial results.; Ghidra Program checkpoint mode is disabled: closing discards metadata edits; original executable bytes are unchanged. For stock ELF/PE/Mach-O on Linux/macOS, set REA_GHIDRA_CHECKPOINT_DIR to a private absolute directory before starting REA (restart MCP after changing its startup environment).; Cancelling an active Ghidra request terminates its ephemeral database and discards session annotations. The selected target remains open; the next provider query imports the original artifact again.; Default-space addresses use lowercase 0x-prefixed hexadecimal; other address spaces use <percent-encoded-space>:0x<hex>.; This session uses Ghidra 12.2. The bridge is verified against 12.1.4; other 12.x (>=12.1) builds are accepted and the observed version is reported.; Pseudocode is Ghidra decompiler output, not original source and not text-equivalent to Hopper output.; External functions and functions without an analyzable body return null; other decompiler failures remain explicit.
// pseudocode: provider-specific; not original source


longlong FUN_00004ec0(longlong param_1)

{
  longlong lVar1;
  longlong local_res8 [4];
  undefined4 uVar2;
  
  uVar2 = 0;
  DAT_0000e868 = 0x7fe;
  DAT_0000e878 = 0x20400;
  local_res8[0] = param_1;
  FUN_0000d3dc("",0x12,(byte *)L"%02d.%02d.%02d",2);
  lVar1 = (**(code **)(DAT_0000e8c8 + 0x118))(DAT_00000b78,0xcb8,local_res8,0,0,CONCAT44(uVar2,2));
  if (-1 < lVar1) {
    DAT_0000e890 = *(undefined8 *)(local_res8[0] + 0x48);
    DAT_0000e870 = 4000;
  }
  return lVar1;
}

