// rea decompile_all
// name: FUN_000080f8
// address: 0x80f8
// body: available
// range: 0x80f8-0x8170 inclusive
// non_contiguous: false
// provider: Ghidra 12.2 (ghidra)
// analysis_profile: b722ba9b533187cab24b8570d037a38800b27dcb998dd0477927ae67009e267f
// limitations: The session serves operations only after Ghidra reports default auto-analysis complete; incomplete analysis does not expose partial results.; Ghidra Program checkpoint mode is disabled: closing discards metadata edits; original executable bytes are unchanged. For stock ELF/PE/Mach-O on Linux/macOS, set REA_GHIDRA_CHECKPOINT_DIR to a private absolute directory before starting REA (restart MCP after changing its startup environment).; Cancelling an active Ghidra request terminates its ephemeral database and discards session annotations. The selected target remains open; the next provider query imports the original artifact again.; Default-space addresses use lowercase 0x-prefixed hexadecimal; other address spaces use <percent-encoded-space>:0x<hex>.; This session uses Ghidra 12.2. The bridge is verified against 12.1.4; other 12.x (>=12.1) builds are accepted and the observed version is reported.; Pseudocode is Ghidra decompiler output, not original source and not text-equivalent to Hopper output.; External functions and functions without an analyzable body return null; other decompiler failures remain explicit.
// pseudocode: provider-specific; not original source


void FUN_000080f8(char param_1,undefined2 param_2,undefined2 param_3)

{
  longlong lVar1;
  longlong lVar2;
  char cVar3;
  
  lVar1 = FUN_00007d44(0x1b);
  cVar3 = '\x06';
  lVar2 = FUN_00007d44(6);
  if ((lVar1 != 0) && (3 < *(byte *)(lVar1 + 2))) {
    if (param_1 == cVar3) {
      if (lVar2 != 0) {
        *(undefined2 *)(lVar2 + 0x28) = param_2;
        *(undefined2 *)(lVar2 + 0x2a) = param_3;
      }
    }
    else if (param_1 == '\x05') {
      *(undefined2 *)(lVar1 + 0x14) = param_2;
      *(undefined2 *)(lVar1 + 0x16) = param_3;
    }
    else if (param_1 == '\x04') {
      *(undefined2 *)(lVar1 + 0x10) = param_2;
      *(undefined2 *)(lVar1 + 0x12) = param_3;
    }
  }
  return;
}

