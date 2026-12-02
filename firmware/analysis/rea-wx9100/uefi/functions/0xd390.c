// rea decompile_all
// name: FUN_0000d390
// address: 0xd390
// body: available
// range: 0xd390-0xd3d8 inclusive
// non_contiguous: false
// provider: Ghidra 12.2 (ghidra)
// analysis_profile: b722ba9b533187cab24b8570d037a38800b27dcb998dd0477927ae67009e267f
// limitations: The session serves operations only after Ghidra reports default auto-analysis complete; incomplete analysis does not expose partial results.; Ghidra Program checkpoint mode is disabled: closing discards metadata edits; original executable bytes are unchanged. For stock ELF/PE/Mach-O on Linux/macOS, set REA_GHIDRA_CHECKPOINT_DIR to a private absolute directory before starting REA (restart MCP after changing its startup environment).; Cancelling an active Ghidra request terminates its ephemeral database and discards session annotations. The selected target remains open; the next provider query imports the original artifact again.; Default-space addresses use lowercase 0x-prefixed hexadecimal; other address spaces use <percent-encoded-space>:0x<hex>.; This session uses Ghidra 12.2. The bridge is verified against 12.1.4; other 12.x (>=12.1) builds are accepted and the observed version is reported.; Pseudocode is Ghidra decompiler output, not original source and not text-equivalent to Hopper output.; External functions and functions without an analyzable body return null; other decompiler failures remain explicit.
// pseudocode: provider-specific; not original source


short * FUN_0000d390(short *param_1,short *param_2)

{
  short *psVar1;
  short sVar2;
  longlong lVar3;
  
  lVar3 = 0;
  sVar2 = *param_1;
  psVar1 = param_1;
  while (sVar2 != 0) {
    psVar1 = psVar1 + 1;
    lVar3 = lVar3 + 1;
    sVar2 = *psVar1;
  }
  sVar2 = *param_2;
  psVar1 = param_1 + lVar3;
  if (sVar2 != 0) {
    lVar3 = (longlong)param_2 - (longlong)psVar1;
    do {
      *psVar1 = sVar2;
      psVar1 = psVar1 + 1;
      sVar2 = *(short *)(lVar3 + (longlong)psVar1);
    } while (sVar2 != 0);
  }
  *psVar1 = 0;
  return param_1;
}

