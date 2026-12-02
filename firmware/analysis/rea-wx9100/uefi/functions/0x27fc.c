// rea decompile_all
// name: FUN_000027fc
// address: 0x27fc
// body: available
// range: 0x27fc-0x285c inclusive
// non_contiguous: false
// provider: Ghidra 12.2 (ghidra)
// analysis_profile: b722ba9b533187cab24b8570d037a38800b27dcb998dd0477927ae67009e267f
// limitations: The session serves operations only after Ghidra reports default auto-analysis complete; incomplete analysis does not expose partial results.; Ghidra Program checkpoint mode is disabled: closing discards metadata edits; original executable bytes are unchanged. For stock ELF/PE/Mach-O on Linux/macOS, set REA_GHIDRA_CHECKPOINT_DIR to a private absolute directory before starting REA (restart MCP after changing its startup environment).; Cancelling an active Ghidra request terminates its ephemeral database and discards session annotations. The selected target remains open; the next provider query imports the original artifact again.; Default-space addresses use lowercase 0x-prefixed hexadecimal; other address spaces use <percent-encoded-space>:0x<hex>.; This session uses Ghidra 12.2. The bridge is verified against 12.1.4; other 12.x (>=12.1) builds are accepted and the observed version is reported.; Pseudocode is Ghidra decompiler output, not original source and not text-equivalent to Hopper output.; External functions and functions without an analyzable body return null; other decompiler failures remain explicit.
// pseudocode: provider-specific; not original source


longlong FUN_000027fc(uint param_1,longlong param_2)

{
  longlong lVar1;
  byte bVar2;
  bool bVar3;
  
  bVar2 = 0;
  lVar1 = param_2 + 0x188;
  if (*(byte *)(param_2 + 0x10e) != 0) {
    do {
      if ((param_1 & 0x80000000) == 0) {
        bVar3 = param_1 == *(uint *)(lVar1 + 0x78);
LAB_00002845:
        if (bVar3) {
          return lVar1;
        }
      }
      else if ((param_1 & 0xf) == *(byte *)(lVar1 + 0x72) - 1) {
        bVar3 = ((byte)(param_1 >> 8) & 0xf) == *(byte *)(lVar1 + 0x73);
        goto LAB_00002845;
      }
      bVar2 = bVar2 + 1;
      lVar1 = lVar1 + 0x98;
    } while (bVar2 < *(byte *)(param_2 + 0x10e));
  }
  return 0;
}

