// rea decompile_all
// name: FUN_00007704
// address: 0x7704
// body: available
// range: 0x7704-0x7744 inclusive
// non_contiguous: false
// provider: Ghidra 12.2 (ghidra)
// analysis_profile: b722ba9b533187cab24b8570d037a38800b27dcb998dd0477927ae67009e267f
// limitations: The session serves operations only after Ghidra reports default auto-analysis complete; incomplete analysis does not expose partial results.; Ghidra Program checkpoint mode is disabled: closing discards metadata edits; original executable bytes are unchanged. For stock ELF/PE/Mach-O on Linux/macOS, set REA_GHIDRA_CHECKPOINT_DIR to a private absolute directory before starting REA (restart MCP after changing its startup environment).; Cancelling an active Ghidra request terminates its ephemeral database and discards session annotations. The selected target remains open; the next provider query imports the original artifact again.; Default-space addresses use lowercase 0x-prefixed hexadecimal; other address spaces use <percent-encoded-space>:0x<hex>.; This session uses Ghidra 12.2. The bridge is verified against 12.1.4; other 12.x (>=12.1) builds are accepted and the observed version is reported.; Pseudocode is Ghidra decompiler output, not original source and not text-equivalent to Hopper output.; External functions and functions without an analyzable body return null; other decompiler failures remain explicit.
// pseudocode: provider-specific; not original source


char * FUN_00007704(ushort param_1,char param_2)

{
  char *pcVar1;
  ulonglong uVar2;
  
  uVar2 = (ulonglong)param_1;
  if (param_1 != 0) {
    pcVar1 = (char *)FUN_00007d44(0x16);
    uVar2 = uVar2 & 0xffff;
    while( true ) {
      pcVar1 = pcVar1 + uVar2;
      if (*pcVar1 == -1) break;
      if (*pcVar1 == param_2) {
        return pcVar1;
      }
      uVar2 = (ulonglong)(byte)pcVar1[1];
    }
  }
  return (char *)0x0;
}

