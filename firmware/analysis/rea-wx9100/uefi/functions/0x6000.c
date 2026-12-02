// rea decompile_all
// name: FUN_00006000
// address: 0x6000
// body: available
// range: 0x6000-0x6319 inclusive
// non_contiguous: false
// provider: Ghidra 12.2 (ghidra)
// analysis_profile: b722ba9b533187cab24b8570d037a38800b27dcb998dd0477927ae67009e267f
// limitations: The session serves operations only after Ghidra reports default auto-analysis complete; incomplete analysis does not expose partial results.; Ghidra Program checkpoint mode is disabled: closing discards metadata edits; original executable bytes are unchanged. For stock ELF/PE/Mach-O on Linux/macOS, set REA_GHIDRA_CHECKPOINT_DIR to a private absolute directory before starting REA (restart MCP after changing its startup environment).; Cancelling an active Ghidra request terminates its ephemeral database and discards session annotations. The selected target remains open; the next provider query imports the original artifact again.; Default-space addresses use lowercase 0x-prefixed hexadecimal; other address spaces use <percent-encoded-space>:0x<hex>.; This session uses Ghidra 12.2. The bridge is verified against 12.1.4; other 12.x (>=12.1) builds are accepted and the observed version is reported.; Pseudocode is Ghidra decompiler output, not original source and not text-equivalent to Hopper output.; External functions and functions without an analyzable body return null; other decompiler failures remain explicit.
// pseudocode: provider-specific; not original source


undefined1 FUN_00006000(longlong param_1)

{
  ushort uVar1;
  undefined4 uVar2;
  byte bVar3;
  byte bVar4;
  undefined1 uVar5;
  ushort uVar6;
  undefined1 *puVar7;
  longlong lVar8;
  undefined8 uVar9;
  ulonglong uVar10;
  uint uVar11;
  undefined8 uVar12;
  char cVar13;
  ulonglong uVar14;
  
  uVar6 = *(ushort *)(param_1 + 0xc) & 0xff;
  uVar14 = 0;
  cVar13 = '\0';
  uVar11 = (uint)*(byte *)(param_1 + 0x129) * 0xa8c;
  if ((((uVar6 == 0x14) || (uVar6 == 0xe)) && (0x13 < *(byte *)(param_1 + 0x128))) &&
     (*(byte *)(param_1 + 0x129) == 0)) {
    for (uVar10 = 7; *(short *)(param_1 + 0x3d0 + uVar10 * 2) == 0;
        uVar10 = (ulonglong)(byte)((char)uVar10 - 1)) {
    }
    uVar11 = (uint)*(ushort *)(param_1 + 0x3d0 + uVar10 * 2) * 2;
  }
  uVar6 = *(ushort *)(param_1 + 0xc) & 0xff;
  if ((uVar6 != 0x14) && (uVar6 != 0xe)) {
    puVar7 = FUN_00009530(*(short *)(param_1 + 0x14),'\0');
    if ((uint)puVar7 < uVar11) {
      uVar11 = (uint)puVar7;
    }
  }
  uVar12 = 0xff;
  if (*(short *)(param_1 + 0x3d0) == 0) {
    *(undefined4 *)(param_1 + 0x254) = 0x3f48;
    *(undefined1 *)(param_1 + 699) = 1;
    if (26999 < uVar11) {
      *(undefined4 *)(param_1 + 600) = 27000;
      *(undefined1 *)(param_1 + 699) = 2;
    }
    if (53999 < uVar11) {
      *(undefined4 *)(param_1 + 0x25c) = 54000;
      *(undefined1 *)(param_1 + 699) = 3;
    }
    if (80999 < uVar11) {
      *(undefined4 *)(param_1 + 0x260) = 81000;
      *(undefined1 *)(param_1 + 699) = 4;
    }
  }
  else {
    bVar3 = 0;
    do {
      uVar10 = (ulonglong)bVar3;
      uVar1 = *(ushort *)(param_1 + 0x3d0 + uVar10 * 2);
      if ((uVar1 == 0) || ((ushort)(uVar11 >> 1) < uVar1)) break;
      bVar3 = bVar3 + 1;
      *(uint *)(param_1 + 0x254 + uVar10 * 4) = (uint)uVar1 * 2;
    } while (bVar3 < 8);
    *(byte *)(param_1 + 699) = bVar3;
  }
  if (((*(byte *)(param_1 + 4) & 1) != 0) && (*(char *)(param_1 + 0x3ae) != '\0')) {
    *(undefined1 *)(param_1 + 0x2ba) = *(undefined1 *)(param_1 + 0x341);
    *(undefined1 *)(param_1 + 0x2b9) = 0;
    if (*(char *)(param_1 + 699) != '\0') {
      do {
        if (*(int *)(param_1 + 0x254 + (ulonglong)*(byte *)(param_1 + 0x2b9) * 4) ==
            *(int *)(param_1 + 0x354)) goto LAB_00006304;
        bVar3 = *(byte *)(param_1 + 0x2b9) + 1;
        *(byte *)(param_1 + 0x2b9) = bVar3;
      } while (bVar3 < *(byte *)(param_1 + 699));
    }
  }
  *(undefined1 *)(param_1 + 0x340) = 0;
  *(char *)(param_1 + 0x2b9) = *(char *)(param_1 + 699) + -1;
  *(undefined1 *)(param_1 + 0x343) = *(undefined1 *)(param_1 + 0x11);
  lVar8 = FUN_00007d44(0x1b);
  if (3 < *(byte *)(lVar8 + 2)) {
    uVar9 = FUN_00009878(*(short *)(param_1 + 0x14));
    if ((char)uVar9 == '\0') {
      cVar13 = '\x03';
    }
    else {
      cVar13 = (char)uVar9 + '\b';
    }
  }
  *(char *)(param_1 + 0x33c) = cVar13;
  bVar4 = *(byte *)(param_1 + 0x12a) & 0xf;
  bVar3 = 1;
  if (bVar4 != 0) {
    bVar3 = bVar4;
  }
  *(byte *)(param_1 + 0x2ba) = bVar3;
  if ((uVar6 == 0x14) || (uVar6 == 0xe)) {
LAB_00006304:
    uVar5 = 0;
  }
  else {
LAB_00006212:
    uVar5 = (undefined1)uVar14;
    if ((*(byte *)(param_1 + 0x2ba) < 2) && (*(char *)(param_1 + 0x2b9) == '\0')) goto LAB_00006306;
    uVar2 = *(undefined4 *)(param_1 + 0x254 + (ulonglong)*(byte *)(param_1 + 0x2b9) * 4);
    *(byte *)(param_1 + 0x341) = *(byte *)(param_1 + 0x2ba);
    *(undefined4 *)(param_1 + 0x354) = uVar2;
    *(undefined4 *)(param_1 + 0x350) = uVar2;
    if (*(ushort *)(param_1 + 0x16) == 0) {
      if ((*(char *)(param_1 + 0xc) == '\x14') && ((*(byte *)(param_1 + 0x131) & 1) != 0))
      goto LAB_0000625c;
LAB_00006283:
      uVar5 = 0;
    }
    else if ((*(byte *)(param_1 + 0x131) & 1) == 0) {
      uVar6 = *(ushort *)(param_1 + 0x16) & (ushort)uVar12;
      if ((uVar6 != 0x23) && (uVar6 != 0x22)) goto LAB_00006283;
      uVar5 = 0x11;
    }
    else {
LAB_0000625c:
      uVar5 = 1;
    }
    *(undefined1 *)(param_1 + 0x348) = uVar5;
    uVar10 = FUN_0000ac1c(param_1);
    uVar14 = uVar10 & 0xff;
    if ((char)uVar10 != '\0') {
      uVar12 = 0xff;
      if (*(byte *)(param_1 + 0x2ba) < 2) {
        bVar4 = *(byte *)(param_1 + 0x12a) & 0xf;
        bVar3 = 1;
        if (bVar4 != 0) {
          bVar3 = bVar4;
        }
        *(char *)(param_1 + 0x2b9) = *(char *)(param_1 + 0x2b9) + -1;
        *(byte *)(param_1 + 0x2ba) = bVar3;
      }
      else {
        *(byte *)(param_1 + 0x2ba) = *(byte *)(param_1 + 0x2ba) >> 1;
      }
      goto LAB_00006212;
    }
    uVar5 = 0;
    if ((*(byte *)(param_1 + 4) & 1) == 0) {
      *(undefined1 *)(param_1 + 4) = 1;
      FUN_0000a808(param_1);
      *(undefined1 *)(param_1 + 4) = 0;
    }
    else {
      FUN_000095bc(0xd,param_1);
    }
  }
LAB_00006306:
  return uVar5;
}

