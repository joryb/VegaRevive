// rea decompile_all
// name: FUN_000043d4
// address: 0x43d4
// body: available
// range: 0x43d4-0x4497 inclusive
// non_contiguous: false
// provider: Ghidra 12.2 (ghidra)
// analysis_profile: b722ba9b533187cab24b8570d037a38800b27dcb998dd0477927ae67009e267f
// limitations: The session serves operations only after Ghidra reports default auto-analysis complete; incomplete analysis does not expose partial results.; Ghidra Program checkpoint mode is disabled: closing discards metadata edits; original executable bytes are unchanged. For stock ELF/PE/Mach-O on Linux/macOS, set REA_GHIDRA_CHECKPOINT_DIR to a private absolute directory before starting REA (restart MCP after changing its startup environment).; Cancelling an active Ghidra request terminates its ephemeral database and discards session annotations. The selected target remains open; the next provider query imports the original artifact again.; Default-space addresses use lowercase 0x-prefixed hexadecimal; other address spaces use <percent-encoded-space>:0x<hex>.; This session uses Ghidra 12.2. The bridge is verified against 12.1.4; other 12.x (>=12.1) builds are accepted and the observed version is reported.; Pseudocode is Ghidra decompiler output, not original source and not text-equivalent to Hopper output.; External functions and functions without an analyzable body return null; other decompiler failures remain explicit.
// pseudocode: provider-specific; not original source


undefined2 FUN_000043d4(short param_1)

{
  short sVar1;
  ushort uVar2;
  longlong lVar3;
  longlong lVar4;
  longlong lVar5;
  ushort uVar6;
  int iVar7;
  
  lVar3 = FUN_00007d44(0x11);
  iVar7 = 0;
  if (param_1 != 0) {
    lVar5 = 0;
    sVar1 = *(short *)(lVar3 + 4);
    while (sVar1 != -1) {
      if (sVar1 == param_1) {
        if (*(short *)(lVar3 + 6 + (longlong)iVar7 * 2) == -1) {
          return 0;
        }
        iVar7 = iVar7 + 1;
        break;
      }
      lVar4 = lVar5 * 2;
      iVar7 = iVar7 + 1;
      lVar5 = lVar5 + 1;
      sVar1 = *(short *)(lVar3 + 6 + lVar4);
    }
  }
  lVar5 = (longlong)iVar7;
  if (*(short *)(lVar3 + 4 + lVar5 * 2) != -1) {
    uVar6 = *(ushort *)(lVar3 + 4 + lVar5 * 2);
    do {
      lVar4 = FUN_00007d44(0x16);
      if (*(byte *)(lVar4 + 3) < 4) {
        uVar2 = 0;
      }
      else {
        uVar2 = *(ushort *)(lVar4 + 4);
      }
      if ((uVar2 & uVar6) != 0) {
        return *(undefined2 *)(lVar3 + 4 + (longlong)iVar7 * 2);
      }
      uVar6 = *(ushort *)(lVar3 + 6 + lVar5 * 2);
      lVar5 = lVar5 + 1;
      iVar7 = iVar7 + 1;
    } while (uVar6 != 0xffff);
  }
  return 0;
}

