// rea decompile_all
// name: FUN_00004498
// address: 0x4498
// body: available
// range: 0x4498-0x467b inclusive
// non_contiguous: false
// provider: Ghidra 12.2 (ghidra)
// analysis_profile: b722ba9b533187cab24b8570d037a38800b27dcb998dd0477927ae67009e267f
// limitations: The session serves operations only after Ghidra reports default auto-analysis complete; incomplete analysis does not expose partial results.; Ghidra Program checkpoint mode is disabled: closing discards metadata edits; original executable bytes are unchanged. For stock ELF/PE/Mach-O on Linux/macOS, set REA_GHIDRA_CHECKPOINT_DIR to a private absolute directory before starting REA (restart MCP after changing its startup environment).; Cancelling an active Ghidra request terminates its ephemeral database and discards session annotations. The selected target remains open; the next provider query imports the original artifact again.; Default-space addresses use lowercase 0x-prefixed hexadecimal; other address spaces use <percent-encoded-space>:0x<hex>.; This session uses Ghidra 12.2. The bridge is verified against 12.1.4; other 12.x (>=12.1) builds are accepted and the observed version is reported.; Pseudocode is Ghidra decompiler output, not original source and not text-equivalent to Hopper output.; External functions and functions without an analyzable body return null; other decompiler failures remain explicit.
// pseudocode: provider-specific; not original source


undefined8 FUN_00004498(void)

{
  undefined2 uVar1;
  undefined6 uVar2;
  ushort uVar3;
  undefined6 extraout_var;
  char *pcVar4;
  undefined8 uVar5;
  longlong lVar6;
  undefined2 *puVar7;
  char *pcVar8;
  undefined6 extraout_var_00;
  char cVar9;
  int iVar10;
  ushort uVar11;
  uint *puVar12;
  longlong lVar13;
  ulonglong uVar14;
  short sVar15;
  
  sVar15 = 0;
  uVar3 = FUN_000043d4(0);
  uVar2 = extraout_var;
  while (uVar3 != 0) {
    pcVar4 = FUN_00004298(uVar3);
    if (pcVar4 != (char *)0x0) {
      sVar15 = sVar15 + 1;
      FUN_0000e760((undefined4 *)pcVar4,0,0x3ec);
      uVar5 = FUN_00007640(uVar3);
      lVar13 = 0xfb;
      uVar11 = (ushort)uVar5;
      do {
        lVar6 = lVar13;
        FUN_0000a3ec(uVar11,0);
        uVar11 = uVar11 + 4;
        lVar13 = lVar6 + -1;
      } while (lVar13 != 0);
      iVar10 = (int)lVar6 + 0x15;
      puVar12 = (uint *)(pcVar4 + 8);
      lVar13 = FUN_00007d44((ushort)iVar10);
      *(ushort *)puVar12 = uVar3;
      pcVar4[0x16] = '\0';
      pcVar4[0x17] = '\0';
      pcVar4[0xe] = '\0';
      pcVar4[0xf] = '\0';
      pcVar4[10] = '\0';
      pcVar4[0xb] = '\0';
      pcVar4[0x10] = '\0';
      pcVar4[0x11] = '\0';
      if (lVar13 == 0) {
        uVar14 = 4;
      }
      else {
        lVar6 = FUN_00007d44((ushort)iVar10);
        uVar14 = (ulonglong)(iVar10 - 0x12U);
        if (*(byte *)(lVar6 + 3) < (byte)(iVar10 - 0x12U)) {
          uVar11 = 0;
        }
        else {
          uVar11 = *(ushort *)(lVar6 + 4);
        }
        if ((((uVar3 & uVar11) != 0) && (3 < *(byte *)(lVar13 + 3))) &&
           (puVar7 = (undefined2 *)FUN_000077dc(uVar3), puVar7 != (undefined2 *)0x0)) {
          *(undefined2 *)(pcVar4 + 0xc) = *puVar7;
          *(undefined2 *)(pcVar4 + 0x14) = puVar7[2];
          uVar1 = puVar7[3];
          pcVar4[0xe] = '\0';
          pcVar4[0xf] = '\0';
          *(undefined2 *)(pcVar4 + 0x16) = uVar1;
          pcVar4[10] = '\0';
          pcVar4[0xb] = '\0';
          lVar13 = FUN_000077dc(uVar3);
          if (lVar13 == 0) {
            pcVar8 = (char *)0x0;
          }
          else {
            pcVar8 = FUN_00007704(*(ushort *)(lVar13 + 2),'\x01');
          }
          if (pcVar8 == (char *)0x0) {
            cVar9 = '\0';
          }
          else {
            cVar9 = pcVar8[2];
          }
          pcVar4[0x10] = cVar9;
          lVar13 = FUN_000077dc(uVar3);
          if (lVar13 == 0) {
            pcVar8 = (char *)0x0;
          }
          else {
            pcVar8 = FUN_00007704(*(ushort *)(lVar13 + 2),'\x02');
          }
          if (pcVar8 == (char *)0x0) {
            cVar9 = '\0';
          }
          else {
            cVar9 = pcVar8[2];
          }
          pcVar4[0x11] = cVar9;
        }
      }
      uVar11 = (ushort)uVar5 + 8;
      lVar13 = 8;
      do {
        FUN_0000a3ec(uVar11,*puVar12);
        puVar12 = (uint *)((longlong)puVar12 + uVar14);
        uVar11 = uVar11 + (short)uVar14;
        lVar13 = lVar13 + -1;
      } while (lVar13 != 0);
    }
    uVar3 = FUN_000043d4(uVar3);
    uVar2 = extraout_var_00;
  }
  return CONCAT62(uVar2,sVar15);
}

