// rea decompile_all
// name: FUN_00001828
// address: 0x1828
// body: available
// range: 0x1828-0x1e21 inclusive
// non_contiguous: false
// provider: Ghidra 12.2 (ghidra)
// analysis_profile: b722ba9b533187cab24b8570d037a38800b27dcb998dd0477927ae67009e267f
// limitations: The session serves operations only after Ghidra reports default auto-analysis complete; incomplete analysis does not expose partial results.; Ghidra Program checkpoint mode is disabled: closing discards metadata edits; original executable bytes are unchanged. For stock ELF/PE/Mach-O on Linux/macOS, set REA_GHIDRA_CHECKPOINT_DIR to a private absolute directory before starting REA (restart MCP after changing its startup environment).; Cancelling an active Ghidra request terminates its ephemeral database and discards session annotations. The selected target remains open; the next provider query imports the original artifact again.; Default-space addresses use lowercase 0x-prefixed hexadecimal; other address spaces use <percent-encoded-space>:0x<hex>.; This session uses Ghidra 12.2. The bridge is verified against 12.1.4; other 12.x (>=12.1) builds are accepted and the observed version is reported.; Pseudocode is Ghidra decompiler output, not original source and not text-equivalent to Hopper output.; External functions and functions without an analyzable body return null; other decompiler failures remain explicit.
// pseudocode: provider-specific; not original source


longlong FUN_00001828(longlong param_1,undefined8 param_2,uint *param_3)

{
  uint uVar1;
  uint *puVar2;
  char cVar3;
  ushort uVar4;
  longlong lVar5;
  longlong lVar6;
  undefined8 *puVar7;
  undefined8 uVar8;
  byte *pbVar9;
  undefined8 *puVar10;
  int iVar11;
  uint *puVar12;
  ulonglong uVar13;
  short sVar14;
  undefined1 uVar15;
  uint uVar16;
  uint local_res8 [2];
  uint *local_res18;
  uint *local_res20;
  
  local_res8[0] = 0;
  local_res20 = (uint *)0x0;
  local_res18 = param_3;
  lVar5 = (**(code **)(DAT_0000e8c8 + 0x118))
                    (param_2,0xc48,&local_res20,*(undefined8 *)(param_1 + 0x28),param_2,0x10);
  if ((lVar5 < 0) && (lVar5 != -0x7fffffffffffffec)) {
    return lVar5;
  }
  lVar6 = FUN_00003284(&local_res18);
  if (lVar6 == -0x7ffffffffffffffe) {
    if (-1 < lVar5) {
      (**(code **)(DAT_0000e8c8 + 0x120))(param_2,0xc48,*(undefined8 *)(param_1 + 0x28),param_2);
    }
  }
  else {
    if (DAT_0000e7f8 == 0) {
      puVar7 = (undefined8 *)FUN_0000e2bc(4,0x998);
      if (puVar7 != (undefined8 *)0x0) {
        lVar6 = 0x998;
        puVar10 = puVar7;
        do {
          lVar6 = lVar6 + -1;
          *(undefined1 *)puVar10 = 0;
          puVar10 = (undefined8 *)((longlong)puVar10 + 1);
        } while (lVar6 != 0);
      }
      if (puVar7 == (undefined8 *)0x0) {
        (**(code **)(DAT_0000e8c8 + 0x120))(param_2,0xc48,*(undefined8 *)(param_1 + 0x28),param_2);
        return -0x7ffffffffffffff7;
      }
      *puVar7 = 0x76444d41;
      puVar7[1] = param_2;
      *(undefined1 *)(puVar7 + 0x1d) = 0;
      puVar7[2] = local_res20;
      *(undefined4 *)(puVar7 + 3) = 6;
      *(undefined4 *)(puVar7 + 0xd) = 0x40000;
      lVar6 = FUN_000028a8(param_1,(longlong)puVar7);
      FUN_00005234(0);
      if (lVar6 < 0) {
        FUN_00005268(1);
        FUN_00001f5c(param_1,(longlong)puVar7);
        return lVar6;
      }
    }
    else {
      puVar7 = DAT_0000e7e8;
    }
    puVar2 = local_res18;
    *(char *)((longlong)puVar7 + 0xc9) = *(char *)((longlong)puVar7 + 0xc9) + '\x01';
    if ((local_res18 != (uint *)0x0) && ((char)*local_res18 == '\x7f')) {
      FUN_000031c8((longlong)puVar7,(longlong)puVar7);
      FUN_00005234(1);
      return 0;
    }
    puVar12 = local_res18;
    uVar8 = FUN_00003114((longlong)puVar7,local_res18,(uint *)((longlong)puVar7 + 0x11c));
    if ((char)uVar8 != '\0') {
      if ((puVar2 == (uint *)0x0) ||
         (*(int *)((longlong)puVar7 + 0x114) != *(int *)((longlong)puVar7 + 0x11c))) {
        if (*(int *)(puVar7 + 0x22) != 0) {
          FUN_00003740(*(ushort *)(puVar7 + 0x22));
          lVar5 = FUN_00007d44(4);
          if (*(byte *)(lVar5 + 2) < 3) {
            uVar16 = 0;
          }
          else {
            uVar16 = FUN_000075c0(0);
            uVar16 = uVar16 & 0xfff;
          }
          uVar1 = *(uint *)((longlong)puVar7 + 0x114);
          *(undefined4 *)((longlong)puVar7 + 0x114) = 0;
          *(uint *)(puVar7 + 0x23) = uVar16;
          if (uVar16 == 0) {
            FUN_00005234(3);
            uVar16 = *(uint *)((longlong)puVar7 + 0x11c);
            if (uVar16 == 0) {
              uVar4 = FUN_00003830();
              uVar16 = (uint)uVar4;
            }
            *(uint *)(puVar7 + 0x116) = uVar16;
            FUN_00002860((longlong)puVar7,(ushort)uVar16);
            FUN_00002050(param_1,(longlong)puVar7);
            puVar12 = local_res20;
            FUN_000022ac(param_1,(char *)local_res20,(longlong)puVar7);
            puVar10 = puVar7 + 0x31;
            uVar13 = 0;
            if (*(char *)((longlong)puVar7 + 0x10e) != '\0') {
              do {
                if (((*(uint *)(puVar7 + 0x116) & (uint)*(ushort *)((longlong)puVar10 + 0x74)) != 0)
                   && (lVar5 = FUN_00003308((longlong)puVar10), -1 < lVar5)) {
                  puVar12 = (uint *)puVar10[0x12];
                  uVar8 = FUN_000053a8(*(ushort *)((longlong)puVar10 + 0x74),(int *)puVar12,
                                       *(ushort *)(puVar10 + 0x11));
                  if ((char)uVar8 == '\0') {
                    FUN_000032d0((longlong)puVar10);
                  }
                  else {
                    *(uint *)(puVar7 + 0x23) =
                         *(uint *)(puVar7 + 0x23) | (uint)*(ushort *)((longlong)puVar10 + 0x74);
                    FUN_00005234(4);
                  }
                }
                uVar13 = uVar13 + 1;
                puVar10 = puVar10 + 0x13;
              } while (uVar13 < *(byte *)((longlong)puVar7 + 0x10e));
            }
          }
          if (*(int *)(puVar7 + 0x23) == 0) {
            iVar11 = 0;
            lVar5 = 0;
            FUN_00002860((longlong)puVar7,0);
            FUN_00005234(iVar11 + 6);
          }
          else {
            lVar5 = FUN_00009078((longlong)puVar7,puVar12);
            if (lVar5 < 0) {
              iVar11 = 0;
              FUN_00002860((longlong)puVar7,0);
              FUN_00005268(iVar11 + 4);
            }
            else {
              FUN_00002860((longlong)puVar7,(ushort)*(undefined4 *)(puVar7 + 0x23));
              if (((*(uint *)(puVar7 + 0x23) & uVar1) == uVar1) &&
                 (*(int *)((longlong)puVar7 + 0x114) == 0)) {
                *(uint *)((longlong)puVar7 + 0x114) = uVar1;
              }
            }
          }
          if (*(int *)(puVar7 + 0x11f) != 0) {
            uVar15 = *(undefined1 *)((longlong)puVar7 + 0x902);
            sVar14 = *(short *)((longlong)puVar7 + 0x8fc);
            lVar6 = FUN_00007d44(0x16);
            if (*(byte *)(lVar6 + 3) < 4) {
              uVar4 = 0;
            }
            else {
              uVar4 = *(ushort *)(lVar6 + 4);
            }
            if (((((uVar4 & 2) != 0) && (sVar14 != 0)) && (lVar6 = FUN_00007d44(6), lVar6 != 0)) &&
               (1 < *(byte *)(lVar6 + 2))) {
              *(short *)(lVar6 + 0x20) = sVar14;
              *(undefined1 *)(lVar6 + 0x38) = uVar15;
            }
          }
          if (*(byte *)(puVar7 + 0x120) != 0) {
            FUN_000074f4((ushort)*(byte *)(puVar7 + 0x120));
          }
          FUN_00002050(param_1,(longlong)puVar7);
          if (((*(int *)((longlong)puVar7 + 0x114) != 0) || (*(int *)(puVar7 + 0x23) != 0)) &&
             (cVar3 = FUN_000022ac(param_1,(char *)local_res20,(longlong)puVar7), cVar3 == '\0')) {
            FUN_00005268(5);
            FUN_00002860((longlong)puVar7,0);
            FUN_00002050(param_1,(longlong)puVar7);
            lVar5 = -0x7ffffffffffffffd;
          }
          FUN_000031c8((longlong)puVar7,(longlong)puVar7);
          if (lVar5 < 0) {
            FUN_000092ac((longlong)puVar7);
            FUN_00005268(6);
            lVar5 = -0x7ffffffffffffffd;
          }
          if (*(char *)((longlong)puVar7 + 0xc9) == '\x01') {
            FUN_00005104(0,local_res8);
          }
          if ((*(int *)((longlong)puVar7 + 0x11c) != 0) &&
             (*(int *)((longlong)puVar7 + 0x11c) != *(int *)((longlong)puVar7 + 0x114))) {
            FUN_00005234(5);
            lVar5 = -0x7ffffffffffffffd;
          }
          if (lVar5 < 0) {
            return lVar5;
          }
          if (((*(byte *)(puVar7 + 0x22) & 2) == 0) &&
             (lVar6 = (**(code **)(DAT_0000e8c8 + 0x150))(DAT_00000b78,0xca8,0xa78,0), -1 < lVar6))
          {
            DAT_0000049c = 0;
          }
          if (DAT_0000e800 != '\0') {
            return lVar5;
          }
          pbVar9 = FUN_00004c24(0xe810,puVar7[0xc]);
          if ((-1 < (longlong)pbVar9) &&
             (pbVar9 = (byte *)FUN_00004ec0(0xe868), -1 < (longlong)pbVar9)) {
            pbVar9 = (byte *)(**(code **)(DAT_0000e8c8 + 0x148))(puVar7 + 1,0xc78,0xa88,0);
          }
          if (pbVar9 == (byte *)0x0) {
            DAT_0000e800 = '\x01';
          }
          return lVar5;
        }
        FUN_00005234(2);
      }
      FUN_000031c8((longlong)puVar7,(longlong)puVar7);
      return 0;
    }
    FUN_00005268(2);
    if (-1 < lVar5) {
      FUN_00002860((longlong)puVar7,0);
      FUN_00002050(param_1,(longlong)puVar7);
      FUN_00001f5c(param_1,(longlong)puVar7);
    }
  }
  return -0x7ffffffffffffffd;
}

