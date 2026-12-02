// rea decompile_all
// name: FUN_00009d30
// address: 0x9d30
// body: available
// range: 0x9d30-0x9ece inclusive
// non_contiguous: false
// provider: Ghidra 12.2 (ghidra)
// analysis_profile: b722ba9b533187cab24b8570d037a38800b27dcb998dd0477927ae67009e267f
// limitations: The session serves operations only after Ghidra reports default auto-analysis complete; incomplete analysis does not expose partial results.; Ghidra Program checkpoint mode is disabled: closing discards metadata edits; original executable bytes are unchanged. For stock ELF/PE/Mach-O on Linux/macOS, set REA_GHIDRA_CHECKPOINT_DIR to a private absolute directory before starting REA (restart MCP after changing its startup environment).; Cancelling an active Ghidra request terminates its ephemeral database and discards session annotations. The selected target remains open; the next provider query imports the original artifact again.; Default-space addresses use lowercase 0x-prefixed hexadecimal; other address spaces use <percent-encoded-space>:0x<hex>.; This session uses Ghidra 12.2. The bridge is verified against 12.1.4; other 12.x (>=12.1) builds are accepted and the observed version is reported.; Pseudocode is Ghidra decompiler output, not original source and not text-equivalent to Hopper output.; External functions and functions without an analyzable body return null; other decompiler failures remain explicit.
// pseudocode: provider-specific; not original source


undefined8 FUN_00009d30(ushort param_1,undefined8 param_2,ushort *param_3)

{
  ushort uVar1;
  ushort *puVar2;
  longlong lVar3;
  ushort uVar4;
  byte bVar5;
  byte bVar6;
  
  lVar3 = *(longlong *)(DAT_0000e7e8 + 0x58);
  param_3[0] = 0;
  param_3[1] = 0;
  param_3[2] = 0;
  param_3[3] = 0;
  param_3[4] = 0;
  param_3[5] = 0;
  param_3[6] = 0;
  param_3[7] = 0;
  param_3[8] = 0;
  param_3[9] = 0;
  param_3[10] = 0;
  param_3[0xb] = 0;
  param_3[0xc] = 0;
  param_3[0xd] = 0;
  param_3[0xe] = 0;
  param_3[0xf] = 0;
  uVar4 = param_1 >> 8;
  bVar5 = (byte)param_1 >> 4;
  bVar6 = (byte)param_1 >> 2 & 3;
  *(undefined1 *)(param_3 + 4) = 2;
  param_3[5] = uVar4;
  *(byte *)((longlong)param_3 + 7) = bVar5;
  *(byte *)(param_3 + 3) = bVar6;
  puVar2 = FUN_00009c54(uVar4,'\0');
  if (puVar2 == (ushort *)0x0) {
    if ((uVar4 < 0x70) || (*(ushort *)(lVar3 + 0x2f30) + 0x70 <= (uint)uVar4)) {
      return 0;
    }
    *param_3 = *(ushort *)(lVar3 + 0x2bb4 + (ulonglong)uVar4 * 8);
    param_3[1] = *(ushort *)(lVar3 + 0x2bb6 + (ulonglong)uVar4 * 8);
  }
  else {
    *param_3 = puVar2[1];
    param_3[1] = puVar2[3];
    param_3[0xb] = *puVar2;
  }
  uVar4 = *param_3;
  if (uVar4 < 0x7fc0) {
    lVar3 = FUN_00007d78(0x2b);
    if (*(byte *)(lVar3 + 3) < 4) {
      uVar4 = uVar4 + 0x1f;
      uVar1 = 0xffe0;
    }
    else {
      uVar4 = uVar4 + 0x3f;
      uVar1 = 0xffc0;
    }
    uVar1 = uVar1 & uVar4;
  }
  else {
    uVar1 = 0x7fc0;
  }
  param_3[2] = uVar1;
  param_3[10] = (short)(((uint)uVar1 * (uint)param_3[1] << bVar6) >> 0x10) + 1;
  if (bVar6 == 1) {
    if (bVar5 == 0) {
      *(undefined1 *)((longlong)param_3 + 0xd) = 10;
      *(undefined1 *)(param_3 + 7) = 5;
    }
    else {
      if (bVar5 != 1) goto LAB_00009eb0;
      *(undefined1 *)((longlong)param_3 + 0xd) = 0xb;
      *(undefined1 *)(param_3 + 7) = 6;
    }
    *(undefined1 *)(param_3 + 6) = 5;
    *(undefined1 *)((longlong)param_3 + 0xf) = 5;
    *(undefined1 *)(param_3 + 8) = 5;
  }
  else {
    if ((bVar6 != 2) || (bVar5 != 0)) goto LAB_00009eb0;
    *(undefined1 *)(param_3 + 6) = 8;
    *(undefined1 *)((longlong)param_3 + 0xd) = 0x10;
    *(undefined1 *)(param_3 + 7) = 8;
    *(undefined1 *)((longlong)param_3 + 0xf) = 8;
    *(undefined1 *)(param_3 + 8) = 8;
  }
  *(undefined1 *)((longlong)param_3 + 0x11) = 0;
  *(undefined1 *)(param_3 + 9) = 0;
  *(undefined1 *)((longlong)param_3 + 0x13) = 0;
LAB_00009eb0:
  return CONCAT71((uint7)(byte)(param_3[1] >> 8),1);
}

