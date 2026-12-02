// rea decompile_all
// name: FUN_0000875c
// address: 0x875c
// body: available
// range: 0x875c-0x87cc inclusive
// non_contiguous: false
// provider: Ghidra 12.2 (ghidra)
// analysis_profile: b722ba9b533187cab24b8570d037a38800b27dcb998dd0477927ae67009e267f
// limitations: The session serves operations only after Ghidra reports default auto-analysis complete; incomplete analysis does not expose partial results.; Ghidra Program checkpoint mode is disabled: closing discards metadata edits; original executable bytes are unchanged. For stock ELF/PE/Mach-O on Linux/macOS, set REA_GHIDRA_CHECKPOINT_DIR to a private absolute directory before starting REA (restart MCP after changing its startup environment).; Cancelling an active Ghidra request terminates its ephemeral database and discards session annotations. The selected target remains open; the next provider query imports the original artifact again.; Default-space addresses use lowercase 0x-prefixed hexadecimal; other address spaces use <percent-encoded-space>:0x<hex>.; This session uses Ghidra 12.2. The bridge is verified against 12.1.4; other 12.x (>=12.1) builds are accepted and the observed version is reported.; Pseudocode is Ghidra decompiler output, not original source and not text-equivalent to Hopper output.; External functions and functions without an analyzable body return null; other decompiler failures remain explicit.
// pseudocode: provider-specific; not original source


ulonglong FUN_0000875c(ushort param_1,undefined1 *param_2,undefined1 *param_3)

{
  ushort uVar1;
  longlong lVar2;
  ushort uVar3;
  
  uVar3 = 0;
  lVar2 = 0;
  while (((uVar1 = *(ushort *)(lVar2 + 0x9fa), uVar1 == 0 || (param_1 < uVar1)) ||
         (*(ushort *)(lVar2 + 0x9fc) < param_1))) {
    uVar3 = uVar3 + 1;
    lVar2 = (ulonglong)uVar3 * 6;
    if (*(char *)(lVar2 + 0x9f8) == '\0') {
      return (ulonglong)uVar3 & 0xffffffffffffff00;
    }
  }
  *param_2 = *(undefined1 *)((ulonglong)uVar3 * 6 + 0x9f8);
  *param_3 = *(undefined1 *)((ulonglong)uVar3 * 6 + 0x9f9);
  return CONCAT71((uint7)(byte)(uVar1 >> 8),1);
}

