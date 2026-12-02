// rea decompile_all
// name: FUN_0000bd10
// address: 0xbd10
// body: available
// range: 0xbd10-0xc060 inclusive
// non_contiguous: false
// provider: Ghidra 12.2 (ghidra)
// analysis_profile: b722ba9b533187cab24b8570d037a38800b27dcb998dd0477927ae67009e267f
// limitations: The session serves operations only after Ghidra reports default auto-analysis complete; incomplete analysis does not expose partial results.; Ghidra Program checkpoint mode is disabled: closing discards metadata edits; original executable bytes are unchanged. For stock ELF/PE/Mach-O on Linux/macOS, set REA_GHIDRA_CHECKPOINT_DIR to a private absolute directory before starting REA (restart MCP after changing its startup environment).; Cancelling an active Ghidra request terminates its ephemeral database and discards session annotations. The selected target remains open; the next provider query imports the original artifact again.; Default-space addresses use lowercase 0x-prefixed hexadecimal; other address spaces use <percent-encoded-space>:0x<hex>.; This session uses Ghidra 12.2. The bridge is verified against 12.1.4; other 12.x (>=12.1) builds are accepted and the observed version is reported.; Pseudocode is Ghidra decompiler output, not original source and not text-equivalent to Hopper output.; External functions and functions without an analyzable body return null; other decompiler failures remain explicit.
// pseudocode: provider-specific; not original source


int FUN_0000bd10(longlong param_1,undefined8 param_2,ushort param_3)

{
  undefined2 uVar1;
  undefined2 *puVar2;
  bool bVar3;
  bool bVar4;
  bool bVar5;
  ushort uVar6;
  longlong lVar7;
  ushort *puVar8;
  undefined8 uVar9;
  ushort uVar10;
  ushort *puVar11;
  ushort uVar12;
  uint *puVar13;
  ushort uVar14;
  int iVar15;
  ulonglong uVar16;
  ulonglong uVar17;
  ulonglong uVar18;
  ulonglong uVar19;
  ushort local_res20;
  ushort local_168;
  uint local_164;
  uint local_160;
  uint local_15c;
  ushort local_158;
  undefined8 local_156;
  undefined8 local_14e;
  undefined8 local_146;
  undefined4 local_13e;
  undefined2 local_13a;
  ushort local_138 [128];
  
  puVar13 = (uint *)0x0;
  local_156 = 0;
  local_14e = 0;
  local_146 = 0;
  local_13e = 0;
  local_13a = 0;
  lVar7 = 0x100;
  iVar15 = 0;
  local_158 = 0;
  local_164 = 0;
  local_160 = 0;
  puVar11 = local_138;
  do {
    lVar7 = lVar7 + -1;
    *(undefined1 *)puVar11 = 0;
    puVar11 = (ushort *)((longlong)puVar11 + 1);
  } while (lVar7 != 0);
  puVar11 = local_138;
  uVar14 = 0;
  uVar10 = 0;
  bVar3 = false;
  uVar12 = *(ushort *)(*(longlong *)(DAT_0000e7e8 + 0x58) + 0x2f30);
  bVar4 = false;
  bVar5 = false;
  puVar8 = (ushort *)FUN_00007d44(0xd);
  if (puVar8 == (ushort *)0x0) {
    puVar8 = (ushort *)0x0;
  }
  else {
    uVar10 = (ushort)((ulonglong)*puVar8 - 4 >> 2);
    puVar8 = puVar8 + 2;
  }
  if (uVar10 != 0) {
    uVar18 = (ulonglong)uVar10;
    puVar13 = (uint *)(puVar8 + 1);
    bVar3 = false;
    bVar4 = false;
    bVar5 = false;
    do {
      uVar10 = (ushort)*puVar13;
      if ((uVar10 >> 8 < 0x70) || (0x87 < uVar10 >> 8)) {
        *puVar11 = uVar10;
        puVar11 = puVar11 + 1;
        uVar14 = uVar14 + 1;
      }
      uVar10 = uVar10 & 0xff;
      if (uVar10 == 2) {
        bVar3 = true;
      }
      if (uVar10 == 0x16) {
        bVar4 = true;
      }
      if (uVar10 == 10) {
        bVar5 = true;
      }
      puVar13 = puVar13 + 1;
      uVar18 = uVar18 - 1;
    } while (uVar18 != 0);
  }
  if (uVar12 != 0) {
    uVar18 = (ulonglong)uVar12;
    puVar13 = (uint *)0x7016;
    do {
      uVar12 = (ushort)puVar13;
      if (bVar3) {
        *puVar11 = uVar12 - 0x14;
        puVar11 = puVar11 + 1;
        uVar14 = uVar14 + 1;
      }
      if (bVar4) {
        *puVar11 = uVar12;
        puVar11 = puVar11 + 1;
        uVar14 = uVar14 + 1;
      }
      if (bVar5) {
        *puVar11 = uVar12 - 0xc;
        puVar11 = puVar11 + 1;
        uVar14 = uVar14 + 1;
      }
      puVar13 = (uint *)(ulonglong)(ushort)(uVar12 + 0x100);
      uVar18 = uVar18 - 1;
    } while (uVar18 != 0);
  }
  if (uVar14 != 0) {
    puVar13 = (uint *)((ulonglong)uVar14 * 2);
    uVar9 = FUN_0000e2ec(4,(longlong)puVar13);
    *(undefined8 *)(param_1 + 0x90) = uVar9;
  }
  local_15c = FUN_000075c0(5);
  local_15c = local_15c & 0xffff0fff;
  FUN_000083a0(param_3);
  local_res20 = 0;
  local_168 = 0;
  uVar18 = 0;
  if (uVar14 != 0) {
    puVar11 = local_138;
    uVar19 = (ulonglong)uVar14;
    uVar16 = 0;
    do {
      uVar12 = *puVar11;
      puVar13 = (uint *)CONCAT71((int7)((ulonglong)puVar13 >> 8),2);
      uVar9 = FUN_00009d30(uVar12,puVar13,&local_158);
      uVar14 = local_158;
      uVar17 = uVar16;
      if (((((char)uVar9 != '\0') && (local_156._4_1_ == '\x02')) && (0x27f < local_158)) &&
         (uVar10 = (ushort)local_156, 0x1df < (ushort)local_156)) {
        puVar13 = &local_164;
        uVar6 = FUN_00007068(&local_158,(int *)puVar13);
        if (param_3 == (uVar6 & param_3)) {
          puVar13 = (uint *)(ulonglong)local_160;
          if ((local_160 == local_164) || (local_160 != 3)) {
            if ((local_res20 < uVar14) || (local_168 < uVar10)) {
              uVar18 = uVar16 & 0xffff;
              local_res20 = uVar14;
              local_160 = local_164;
              local_168 = uVar10;
            }
          }
          else if (((uVar14 != 800) || (uVar10 != 600)) && ((uVar14 != 0x400 || (uVar10 != 0x300))))
          goto LAB_0000bfe3;
          uVar17 = (ulonglong)((int)uVar16 + 1);
          *(ushort *)(*(longlong *)(param_1 + 0x90) + uVar16 * 2) = uVar12;
        }
      }
LAB_0000bfe3:
      iVar15 = (int)uVar17;
      puVar11 = puVar11 + 1;
      uVar19 = uVar19 - 1;
      uVar16 = uVar17;
    } while (uVar19 != 0);
    if ((short)uVar18 != 0) {
      puVar2 = *(undefined2 **)(param_1 + 0x90);
      uVar1 = *puVar2;
      *puVar2 = puVar2[uVar18];
      *(undefined2 *)(*(longlong *)(param_1 + 0x90) + uVar18 * 2) = uVar1;
    }
  }
  FUN_000083a0((ushort)local_15c);
  if ((iVar15 == 0) && (*(longlong *)(param_1 + 0x90) != 0)) {
    (**(code **)(DAT_0000e8c8 + 0x48))();
    *(undefined8 *)(param_1 + 0x90) = 0;
  }
  return iVar15;
}

