// rea decompile_all
// name: FUN_000077dc
// address: 0x77dc
// body: available
// range: 0x77dc-0x7824 inclusive
// non_contiguous: false
// provider: Ghidra 12.2 (ghidra)
// analysis_profile: b722ba9b533187cab24b8570d037a38800b27dcb998dd0477927ae67009e267f
// limitations: The session serves operations only after Ghidra reports default auto-analysis complete; incomplete analysis does not expose partial results.; Ghidra Program checkpoint mode is disabled: closing discards metadata edits; original executable bytes are unchanged. For stock ELF/PE/Mach-O on Linux/macOS, set REA_GHIDRA_CHECKPOINT_DIR to a private absolute directory before starting REA (restart MCP after changing its startup environment).; Cancelling an active Ghidra request terminates its ephemeral database and discards session annotations. The selected target remains open; the next provider query imports the original artifact again.; Default-space addresses use lowercase 0x-prefixed hexadecimal; other address spaces use <percent-encoded-space>:0x<hex>.; This session uses Ghidra 12.2. The bridge is verified against 12.1.4; other 12.x (>=12.1) builds are accepted and the observed version is reported.; Pseudocode is Ghidra decompiler output, not original source and not text-equivalent to Hopper output.; External functions and functions without an analyzable body return null; other decompiler failures remain explicit.
// pseudocode: provider-specific; not original source


longlong FUN_000077dc(short param_1)

{
  longlong lVar1;
  byte bVar2;
  
  lVar1 = FUN_00007d44(0x16);
  bVar2 = 0;
  if (*(byte *)(lVar1 + 6) != 0) {
    do {
      if (*(short *)(lVar1 + 0x14 + (ulonglong)bVar2 * 0x10) == param_1) {
        return (ulonglong)bVar2 * 0x10 + lVar1 + 8;
      }
      bVar2 = bVar2 + 1;
    } while (bVar2 < *(byte *)(lVar1 + 6));
  }
  return 0;
}

