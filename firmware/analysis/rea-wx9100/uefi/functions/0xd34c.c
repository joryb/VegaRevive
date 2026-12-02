// rea decompile_all
// name: FUN_0000d34c
// address: 0xd34c
// body: available
// range: 0xd34c-0xd38c inclusive
// non_contiguous: false
// provider: Ghidra 12.2 (ghidra)
// analysis_profile: b722ba9b533187cab24b8570d037a38800b27dcb998dd0477927ae67009e267f
// limitations: The session serves operations only after Ghidra reports default auto-analysis complete; incomplete analysis does not expose partial results.; Ghidra Program checkpoint mode is disabled: closing discards metadata edits; original executable bytes are unchanged. For stock ELF/PE/Mach-O on Linux/macOS, set REA_GHIDRA_CHECKPOINT_DIR to a private absolute directory before starting REA (restart MCP after changing its startup environment).; Cancelling an active Ghidra request terminates its ephemeral database and discards session annotations. The selected target remains open; the next provider query imports the original artifact again.; Default-space addresses use lowercase 0x-prefixed hexadecimal; other address spaces use <percent-encoded-space>:0x<hex>.; This session uses Ghidra 12.2. The bridge is verified against 12.1.4; other 12.x (>=12.1) builds are accepted and the observed version is reported.; Pseudocode is Ghidra decompiler output, not original source and not text-equivalent to Hopper output.; External functions and functions without an analyzable body return null; other decompiler failures remain explicit.
// pseudocode: provider-specific; not original source


short * FUN_0000d34c(short *param_1,short *param_2,longlong param_3)

{
  short *psVar1;
  longlong lVar2;
  
  psVar1 = param_1;
  if (param_3 != 0) {
    for (; (*param_2 != 0 && (param_3 != 0)); param_3 = param_3 + -1) {
      *param_1 = *param_2;
      param_2 = param_2 + 1;
      param_1 = param_1 + 1;
    }
    for (lVar2 = param_3 * 2; lVar2 != 0; lVar2 = lVar2 + -1) {
      *(undefined1 *)param_1 = 0;
      param_1 = (short *)((longlong)param_1 + 1);
    }
  }
  return psVar1;
}

