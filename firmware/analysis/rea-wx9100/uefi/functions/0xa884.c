// rea decompile_all
// name: FUN_0000a884
// address: 0xa884
// body: available
// range: 0xa884-0xa8d8 inclusive
// non_contiguous: false
// provider: Ghidra 12.2 (ghidra)
// analysis_profile: b722ba9b533187cab24b8570d037a38800b27dcb998dd0477927ae67009e267f
// limitations: The session serves operations only after Ghidra reports default auto-analysis complete; incomplete analysis does not expose partial results.; Ghidra Program checkpoint mode is disabled: closing discards metadata edits; original executable bytes are unchanged. For stock ELF/PE/Mach-O on Linux/macOS, set REA_GHIDRA_CHECKPOINT_DIR to a private absolute directory before starting REA (restart MCP after changing its startup environment).; Cancelling an active Ghidra request terminates its ephemeral database and discards session annotations. The selected target remains open; the next provider query imports the original artifact again.; Default-space addresses use lowercase 0x-prefixed hexadecimal; other address spaces use <percent-encoded-space>:0x<hex>.; This session uses Ghidra 12.2. The bridge is verified against 12.1.4; other 12.x (>=12.1) builds are accepted and the observed version is reported.; Pseudocode is Ghidra decompiler output, not original source and not text-equivalent to Hopper output.; External functions and functions without an analyzable body return null; other decompiler failures remain explicit.
// pseudocode: provider-specific; not original source


undefined1 FUN_0000a884(char param_1,longlong param_2)

{
  byte bVar1;
  int iVar2;
  
  if (*(char *)(param_2 + 0xc) == '\x14') {
    FUN_00009730(param_1,param_2);
    if (param_1 != '\f') {
      return 1;
    }
    iVar2 = 0;
    do {
      bVar1 = FUN_000093d8(param_2 + 8);
      if (bVar1 != 0) {
        return 1;
      }
      FUN_00008174(1000);
      iVar2 = iVar2 + 1;
    } while (iVar2 < 300);
  }
  return 0;
}

