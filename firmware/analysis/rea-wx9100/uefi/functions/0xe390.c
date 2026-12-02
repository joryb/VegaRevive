// rea decompile_all
// name: FUN_0000e390
// address: 0xe390
// body: available
// range: 0xe390-0xe3d7 inclusive
// non_contiguous: false
// provider: Ghidra 12.2 (ghidra)
// analysis_profile: b722ba9b533187cab24b8570d037a38800b27dcb998dd0477927ae67009e267f
// limitations: The session serves operations only after Ghidra reports default auto-analysis complete; incomplete analysis does not expose partial results.; Ghidra Program checkpoint mode is disabled: closing discards metadata edits; original executable bytes are unchanged. For stock ELF/PE/Mach-O on Linux/macOS, set REA_GHIDRA_CHECKPOINT_DIR to a private absolute directory before starting REA (restart MCP after changing its startup environment).; Cancelling an active Ghidra request terminates its ephemeral database and discards session annotations. The selected target remains open; the next provider query imports the original artifact again.; Default-space addresses use lowercase 0x-prefixed hexadecimal; other address spaces use <percent-encoded-space>:0x<hex>.; This session uses Ghidra 12.2. The bridge is verified against 12.1.4; other 12.x (>=12.1) builds are accepted and the observed version is reported.; Pseudocode is Ghidra decompiler output, not original source and not text-equivalent to Hopper output.; External functions and functions without an analyzable body return null; other decompiler failures remain explicit.
// pseudocode: provider-specific; not original source


char * FUN_0000e390(char *param_1)

{
  bool bVar1;
  char *pcVar2;
  char *pcVar3;
  
  pcVar2 = (char *)0x0;
  if (param_1 != (char *)0x0) {
    pcVar3 = param_1;
    bVar1 = FUN_0000e364(param_1);
    if (bVar1 != (bool)(char)pcVar2) {
      for (; (*param_1 != '\x7f' || (param_1[1] != -1));
          param_1 = param_1 + *(ushort *)(param_1 + 2)) {
      }
      pcVar2 = param_1 + ((ulonglong)*(ushort *)(param_1 + 2) - (longlong)pcVar3);
    }
  }
  return pcVar2;
}

