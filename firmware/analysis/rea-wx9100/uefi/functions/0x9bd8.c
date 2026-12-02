// rea decompile_all
// name: FUN_00009bd8
// address: 0x9bd8
// body: available
// range: 0x9bd8-0x9c53 inclusive
// non_contiguous: false
// provider: Ghidra 12.2 (ghidra)
// analysis_profile: b722ba9b533187cab24b8570d037a38800b27dcb998dd0477927ae67009e267f
// limitations: The session serves operations only after Ghidra reports default auto-analysis complete; incomplete analysis does not expose partial results.; Ghidra Program checkpoint mode is disabled: closing discards metadata edits; original executable bytes are unchanged. For stock ELF/PE/Mach-O on Linux/macOS, set REA_GHIDRA_CHECKPOINT_DIR to a private absolute directory before starting REA (restart MCP after changing its startup environment).; Cancelling an active Ghidra request terminates its ephemeral database and discards session annotations. The selected target remains open; the next provider query imports the original artifact again.; Default-space addresses use lowercase 0x-prefixed hexadecimal; other address spaces use <percent-encoded-space>:0x<hex>.; This session uses Ghidra 12.2. The bridge is verified against 12.1.4; other 12.x (>=12.1) builds are accepted and the observed version is reported.; Pseudocode is Ghidra decompiler output, not original source and not text-equivalent to Hopper output.; External functions and functions without an analyzable body return null; other decompiler failures remain explicit.
// pseudocode: provider-specific; not original source


ushort * FUN_00009bd8(ushort param_1,ushort param_2,char param_3)

{
  undefined1 auVar1 [16];
  ushort *puVar2;
  ushort *puVar3;
  byte bVar4;
  longlong lVar5;
  byte bVar6;
  
  puVar2 = (ushort *)FUN_00007d44(3);
  bVar4 = 0;
  auVar1._8_8_ = 0;
  auVar1._0_8_ = (ulonglong)*puVar2 - 4;
  lVar5 = SUB168(ZEXT816(0x2492492492492493) * auVar1,8);
  puVar3 = puVar2 + 2;
  bVar6 = (byte)((((ulonglong)*puVar2 - 4) - lVar5 >> 1) + lVar5 >> 4);
  if (bVar6 != 0) {
    do {
      if ((puVar3[1] == param_1) && (puVar3[3] == param_2)) {
        if (param_3 == '\0') {
          return puVar3;
        }
        if (param_3 == *(char *)((longlong)puVar3 + 0x1b)) {
          return puVar3;
        }
      }
      bVar4 = bVar4 + 1;
      puVar3 = puVar3 + 0xe;
    } while (bVar4 < bVar6);
  }
  return (ushort *)0x0;
}

