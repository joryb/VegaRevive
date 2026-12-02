// rea decompile_all
// name: FUN_00004c24
// address: 0x4c24
// body: available
// range: 0x4c24-0x4e61 inclusive
// non_contiguous: false
// provider: Ghidra 12.2 (ghidra)
// analysis_profile: b722ba9b533187cab24b8570d037a38800b27dcb998dd0477927ae67009e267f
// limitations: The session serves operations only after Ghidra reports default auto-analysis complete; incomplete analysis does not expose partial results.; Ghidra Program checkpoint mode is disabled: closing discards metadata edits; original executable bytes are unchanged. For stock ELF/PE/Mach-O on Linux/macOS, set REA_GHIDRA_CHECKPOINT_DIR to a private absolute directory before starting REA (restart MCP after changing its startup environment).; Cancelling an active Ghidra request terminates its ephemeral database and discards session annotations. The selected target remains open; the next provider query imports the original artifact again.; Default-space addresses use lowercase 0x-prefixed hexadecimal; other address spaces use <percent-encoded-space>:0x<hex>.; This session uses Ghidra 12.2. The bridge is verified against 12.1.4; other 12.x (>=12.1) builds are accepted and the observed version is reported.; Pseudocode is Ghidra decompiler output, not original source and not text-equivalent to Hopper output.; External functions and functions without an analyzable body return null; other decompiler failures remain explicit.
// pseudocode: provider-specific; not original source


byte * FUN_00004c24(ulonglong param_1,longlong param_2)

{
  uint uVar1;
  longlong lVar2;
  byte *pbVar3;
  ulonglong uVar4;
  short *psVar5;
  byte *pbVar6;
  byte *pbVar7;
  ulonglong *puVar8;
  char *pcVar9;
  longlong lVar10;
  char cVar11;
  byte bVar12;
  ulonglong uVar13;
  byte *pbVar14;
  byte bVar15;
  byte *pbVar16;
  ulonglong local_res8;
  byte local_18 [16];
  
  pbVar16 = (byte *)0x0;
  pbVar14 = local_18;
  local_18[0] = 0;
  uVar13 = 0;
  local_18[1] = 0;
  local_18[2] = 0;
  local_18[3] = 0;
  local_18[4] = 0;
  local_18[5] = 0;
  local_18[6] = 0;
  local_18[7] = 0;
  local_18[8] = 0;
  local_18[9] = 0;
  local_18[10] = 0;
  local_18[0xb] = 0;
  local_18[0xc] = 0;
  local_18[0xd] = 0;
  local_18[0xe] = 0;
  local_18[0xf] = 0;
  local_res8 = param_1 & 0xffffffff00000000;
  psVar5 = &DAT_0000e818;
  DAT_0000e860 = (longlong)
                 (int)((uint)*(ushort *)((ulonglong)*(ushort *)(param_2 + 0x18) + 0x10 + param_2) <<
                      9);
  for (pcVar9 = (char *)((ulonglong)*(ushort *)(param_2 + 0x6e) + param_2); *pcVar9 != '\0';
      pcVar9 = pcVar9 + 1) {
    *psVar5 = (short)*pcVar9;
    psVar5 = psVar5 + 1;
  }
  *psVar5 = 0;
  lVar10 = 10;
  pbVar6 = (byte *)((ulonglong)*(ushort *)(param_2 + 0x6e) + param_2);
  do {
    lVar2 = 0;
    bVar12 = *pbVar6;
    while (bVar12 != 0) {
      lVar2 = lVar2 + 1;
      bVar12 = pbVar6[lVar2];
    }
    lVar10 = lVar10 + -1;
    pbVar6 = pbVar6 + lVar2 + 1;
  } while (lVar10 != 0);
  DAT_0000e810 = FUN_00004e64(pbVar6);
  lVar10 = 7;
  pbVar6 = (byte *)((ulonglong)*(ushort *)(param_2 + 0x6e) + param_2);
  do {
    bVar15 = (byte)pbVar16;
    bVar12 = *pbVar6;
    pbVar7 = pbVar16;
    while (bVar12 != bVar15) {
      pbVar7 = pbVar7 + 1;
      bVar12 = pbVar7[(longlong)pbVar6];
    }
    lVar10 = lVar10 + -1;
    pbVar6 = pbVar6 + 1 + (longlong)pbVar7;
  } while (lVar10 != 0);
  for (; bVar12 = *pbVar6, bVar12 != bVar15; pbVar6 = pbVar6 + 1) {
    pbVar3 = &DAT_00001070;
    pbVar7 = pbVar6;
    if (bVar12 == 0x56) {
      do {
        if (bVar12 == bVar15) break;
        pbVar7 = pbVar7 + 1;
        pbVar3 = pbVar3 + 1;
        bVar12 = *pbVar7;
      } while (bVar12 == *pbVar3);
      if (*pbVar3 == bVar15) goto LAB_00004d41;
    }
    if (*pbVar7 == bVar15) goto LAB_00004d46;
  }
  pbVar6 = pbVar16;
LAB_00004d41:
  if (pbVar6 == pbVar16) {
LAB_00004d46:
    pbVar16 = (byte *)0x8000000000000003;
  }
  else {
    pbVar3 = (byte *)((longlong)&IMAGE_DOS_HEADER_00000000.e_ss + 1);
    pbVar7 = local_18;
    bVar12 = pbVar6[3];
    if (bVar12 != bVar15) {
      do {
        if (pbVar3 <= pbVar16) break;
        *pbVar7 = bVar12;
        pbVar7 = pbVar7 + 1;
        pbVar3 = pbVar3 + -1;
        bVar12 = pbVar7[(longlong)(pbVar6 + 3) - (longlong)local_18];
      } while (bVar12 != bVar15);
      uVar13 = (ulonglong)local_18[0];
    }
    if (pbVar16 < pbVar3) {
      do {
        pbVar3 = pbVar3 + -1;
        *pbVar7 = bVar15;
        pbVar7 = pbVar7 + 1;
      } while (pbVar16 < pbVar3);
      uVar13 = (ulonglong)local_18[0];
    }
    psVar5 = &DAT_0000e840;
    pbVar6 = local_18;
    while ((byte)uVar13 != bVar15) {
      *psVar5 = (short)(char)(byte)uVar13;
      psVar5 = psVar5 + 1;
      pbVar6 = pbVar6 + 1;
      uVar13 = (ulonglong)*pbVar6;
    }
    *psVar5 = (short)pbVar16;
    uVar13 = (ulonglong)pbVar16 & 0xff;
    lVar10 = -0x20;
    do {
      uVar1 = DAT_0000e83c;
      pbVar6 = (byte *)((longlong)&IMAGE_DOS_HEADER_00000000.e_cblp + 1);
      puVar8 = &local_res8;
      bVar12 = *pbVar14;
      while (bVar12 != (byte)pbVar16) {
        if (pbVar6 <= pbVar16) goto LAB_00004e1a;
        pbVar6 = pbVar6 + -1;
        *(byte *)puVar8 = *(byte *)((longlong)puVar8 + lVar10);
        puVar8 = (ulonglong *)((longlong)puVar8 + 1);
        bVar12 = *(byte *)((longlong)puVar8 + lVar10);
      }
      for (; pbVar16 < pbVar6; pbVar6 = pbVar6 + -1) {
        *(byte *)puVar8 = (byte)pbVar16;
        puVar8 = (ulonglong *)((longlong)puVar8 + 1);
      }
LAB_00004e1a:
      uVar4 = FUN_00004e64((byte *)&local_res8);
      pbVar14 = pbVar14 + 4;
      cVar11 = (char)uVar13;
      bVar12 = cVar11 + 1;
      uVar13 = (ulonglong)bVar12;
      lVar10 = lVar10 + 4;
      DAT_0000e83c = uVar1 | (int)uVar4 << (('\x03' - cVar11) * '\b' & 0x1fU);
    } while (bVar12 < 4);
  }
  return pbVar16;
}

