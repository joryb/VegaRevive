// rea decompile_all
// name: FUN_000086e4
// address: 0x86e4
// body: available
// range: 0x86e4-0x875b inclusive
// non_contiguous: false
// provider: Ghidra 12.2 (ghidra)
// analysis_profile: b722ba9b533187cab24b8570d037a38800b27dcb998dd0477927ae67009e267f
// limitations: The session serves operations only after Ghidra reports default auto-analysis complete; incomplete analysis does not expose partial results.; Ghidra Program checkpoint mode is disabled: closing discards metadata edits; original executable bytes are unchanged. For stock ELF/PE/Mach-O on Linux/macOS, set REA_GHIDRA_CHECKPOINT_DIR to a private absolute directory before starting REA (restart MCP after changing its startup environment).; Cancelling an active Ghidra request terminates its ephemeral database and discards session annotations. The selected target remains open; the next provider query imports the original artifact again.; Default-space addresses use lowercase 0x-prefixed hexadecimal; other address spaces use <percent-encoded-space>:0x<hex>.; This session uses Ghidra 12.2. The bridge is verified against 12.1.4; other 12.x (>=12.1) builds are accepted and the observed version is reported.; Pseudocode is Ghidra decompiler output, not original source and not text-equivalent to Hopper output.; External functions and functions without an analyzable body return null; other decompiler failures remain explicit.
// pseudocode: provider-specific; not original source


void FUN_000086e4(char param_1,char param_2,char param_3,char param_4,char param_5,char param_6,
                 char param_7)

{
  longlong lVar1;
  
  lVar1 = FUN_00007d44(6);
  if ((lVar1 != 0) && (*(char *)(lVar1 + 2) != '\x01')) {
    if (param_1 != '\0') {
      *(char *)(lVar1 + 0x2c) = param_1;
    }
    if (param_2 != '\0') {
      *(char *)(lVar1 + 0x2d) = param_2;
    }
    if (param_3 != '\0') {
      *(char *)(lVar1 + 0x2e) = param_3;
    }
    if (param_4 != '\0') {
      *(char *)(lVar1 + 0x2f) = param_4;
    }
    if (param_5 != '\0') {
      *(char *)(lVar1 + 0x30) = param_5;
    }
    if (param_6 != '\0') {
      *(char *)(lVar1 + 0x31) = param_6;
    }
    if (param_7 != '\0') {
      *(char *)(lVar1 + 0x32) = param_7;
    }
  }
  return;
}

