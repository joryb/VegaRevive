// rea decompile_all
// name: FUN_000022ac
// address: 0x22ac
// body: available
// range: 0x22ac-0x26d9 inclusive
// non_contiguous: false
// provider: Ghidra 12.2 (ghidra)
// analysis_profile: b722ba9b533187cab24b8570d037a38800b27dcb998dd0477927ae67009e267f
// limitations: The session serves operations only after Ghidra reports default auto-analysis complete; incomplete analysis does not expose partial results.; Ghidra Program checkpoint mode is disabled: closing discards metadata edits; original executable bytes are unchanged. For stock ELF/PE/Mach-O on Linux/macOS, set REA_GHIDRA_CHECKPOINT_DIR to a private absolute directory before starting REA (restart MCP after changing its startup environment).; Cancelling an active Ghidra request terminates its ephemeral database and discards session annotations. The selected target remains open; the next provider query imports the original artifact again.; Default-space addresses use lowercase 0x-prefixed hexadecimal; other address spaces use <percent-encoded-space>:0x<hex>.; This session uses Ghidra 12.2. The bridge is verified against 12.1.4; other 12.x (>=12.1) builds are accepted and the observed version is reported.; Pseudocode is Ghidra decompiler output, not original source and not text-equivalent to Hopper output.; External functions and functions without an analyzable body return null; other decompiler failures remain explicit.
// pseudocode: provider-specific; not original source


undefined1 FUN_000022ac(longlong param_1,char *param_2,longlong param_3)

{
  undefined1 *puVar1;
  undefined8 uVar2;
  longlong lVar3;
  ushort *puVar4;
  longlong lVar5;
  ulonglong uVar6;
  undefined1 *puVar7;
  byte bVar8;
  undefined8 *puVar9;
  undefined1 uVar10;
  byte bVar11;
  undefined4 uVar12;
  
  puVar9 = (undefined8 *)(param_3 + 0x188);
  uVar10 = 1;
  bVar11 = 0;
  bVar8 = 0;
  if (*(char *)(param_3 + 0x10e) != '\0') {
    uVar6 = (ulonglong)*(byte *)(param_3 + 0x10e);
    puVar4 = (ushort *)(param_3 + 0x1fc);
    do {
      if ((*(uint *)(param_3 + 0x114) & (uint)*puVar4) != 0) {
        bVar11 = bVar11 + 1;
      }
      puVar4 = puVar4 + 0x4c;
      uVar6 = uVar6 - 1;
      bVar8 = bVar11;
    } while (uVar6 != 0);
  }
  bVar11 = 0;
  if (*(char *)(param_3 + 0x10e) != '\0') {
    do {
      if (*(char *)((longlong)puVar9 + 0x71) != '\0') {
        if (puVar9[2] == 0) {
          *(undefined1 *)(puVar9 + 0xe) = 0;
          puVar1 = FUN_0000e4dc(param_2,(undefined1 *)(puVar9 + 1));
          *puVar9 = 0;
          puVar9[2] = puVar1;
          if (puVar9[5] == 0) {
            puVar1 = (undefined1 *)FUN_0000e2bc(4,0x100);
            if (puVar1 != (undefined1 *)0x0) {
              lVar5 = 0x100;
              puVar7 = puVar1;
              do {
                lVar5 = lVar5 + -1;
                *puVar7 = 0;
                puVar7 = puVar7 + 1;
              } while (lVar5 != 0);
            }
            puVar9[5] = puVar1;
          }
          uVar2 = FUN_00005298(*(ushort *)((longlong)puVar9 + 0x74),(undefined1 *)puVar9[5],'\0');
          *(int *)(puVar9 + 4) = (int)uVar2;
          if ((int)uVar2 == 0) {
            (**(code **)(DAT_0000e8c8 + 0x48))(puVar9[5]);
            puVar9[5] = 0;
          }
          uVar12 = 0;
          lVar5 = (**(code **)(DAT_0000e8c8 + 0x148))(puVar9,0xc48,puVar9[2],0xc28,puVar9 + 4,0);
          if (lVar5 < 0) {
            *(undefined1 *)(puVar9 + 0xe) = 1;
            *(undefined1 *)((longlong)puVar9 + 0x71) = 0;
          }
          if (((*(uint *)(param_3 + 0x114) & (uint)*(ushort *)((longlong)puVar9 + 0x74)) != 0) &&
             (*(char *)((longlong)puVar9 + 0x71) != '\0')) {
            lVar5 = FUN_0000273c((longlong)puVar9);
          }
          if ((*(uint *)(param_3 + 0x114) == (uint)*(ushort *)((longlong)puVar9 + 0x74)) &&
             (*(char *)((longlong)puVar9 + 0x71) != '\0')) {
            lVar5 = (**(code **)(DAT_0000e8c8 + 0x148))(puVar9,0xc18);
            if (lVar5 < 0) {
              *(undefined1 *)(puVar9 + 0xe) = 1;
              *(undefined1 *)((longlong)puVar9 + 0x71) = 0;
            }
            else {
              puVar9[9] = param_3 + 0x28;
            }
          }
          if ((-1 < lVar5) &&
             (lVar5 = (**(code **)(DAT_0000e8c8 + 0x118))
                                (*(undefined8 *)(param_3 + 8),0xc58,puVar9 + 3,
                                 *(undefined8 *)(param_1 + 0x28),*puVar9,CONCAT44(uVar12,8)),
             lVar5 < 0)) {
            *(undefined1 *)(puVar9 + 0xe) = 2;
            *(undefined1 *)((longlong)puVar9 + 0x71) = 0;
          }
        }
        else {
          if ((*(char *)((longlong)puVar9 + 0x71) == '\0') || (puVar9[2] == 0)) goto LAB_0000252c;
          *(undefined1 *)(puVar9 + 0xe) = 0;
          if ((*(uint *)(param_3 + 0x114) == (uint)*(ushort *)((longlong)puVar9 + 0x74)) &&
             (lVar5 = param_3 + 0x28, puVar9[9] != lVar5)) {
            lVar3 = (**(code **)(DAT_0000e8c8 + 0x148))(puVar9,0xc18,lVar5,0);
            if (lVar3 < 0) {
              *(undefined1 *)(puVar9 + 0xe) = 1;
              *(undefined1 *)((longlong)puVar9 + 0x71) = 0;
            }
            else {
              puVar9[9] = lVar5;
            }
          }
          if ((*(char *)((longlong)puVar9 + 0x7c) == '\0') &&
             ((*(uint *)(param_3 + 0x114) & (uint)*(ushort *)((longlong)puVar9 + 0x74)) != 0)) {
            FUN_0000273c((longlong)puVar9);
          }
        }
        if (*(char *)(puVar9 + 0xe) != '\0') {
          *(undefined4 *)(param_3 + 0x114) = 0;
          uVar10 = 0;
        }
      }
LAB_0000252c:
      bVar11 = bVar11 + 1;
      puVar9 = puVar9 + 0x13;
    } while (bVar11 < *(byte *)(param_3 + 0x10e));
  }
  bVar11 = 0;
  if ((1 < bVar8) && (*(longlong *)(param_3 + 0x128) == 0)) {
    *(undefined4 *)(param_3 + 0x184) = *(undefined4 *)(param_3 + 0x114);
    puVar1 = (undefined1 *)FUN_0000e2ec(4,(longlong)(int)(bVar8 - 1) * 4 + 8);
    *(undefined1 **)(param_3 + 0x128) = puVar1;
    *puVar1 = 2;
    *(undefined1 *)(*(longlong *)(param_3 + 0x128) + 1) = 3;
    *(short *)(*(longlong *)(param_3 + 0x128) + 2) = ((short)(bVar8 - 1) + 2) * 4;
    bVar8 = 0;
    if (*(char *)(param_3 + 0x10e) != '\0') {
      puVar4 = (ushort *)(param_3 + 0x1fc);
      do {
        if ((*(char *)((longlong)puVar4 + -3) != '\0') &&
           ((*(uint *)(param_3 + 0x114) & (uint)*puVar4) != 0)) {
          *(undefined4 *)(*(longlong *)(param_3 + 0x128) + 4 + (ulonglong)bVar8 * 4) =
               *(undefined4 *)(puVar4 + -0x34);
          if (bVar8 != 0) {
            FUN_0000d390((short *)(param_3 + 0x140),(short *)&DAT_00000e18);
          }
          FUN_0000d390((short *)(param_3 + 0x140),(short *)(puVar4 + -0x12));
          bVar8 = bVar8 + 1;
        }
        bVar11 = bVar11 + 1;
        puVar4 = puVar4 + 0x4c;
      } while (bVar11 < *(byte *)(param_3 + 0x10e));
    }
    puVar1 = FUN_0000e4dc(param_2,*(undefined1 **)(param_3 + 0x128));
    uVar12 = 0;
    *(undefined1 **)(param_3 + 0x130) = puVar1;
    lVar5 = (**(code **)(DAT_0000e8c8 + 0x148))(param_3 + 0x120,0xc48,puVar1,0xc18,param_3 + 0x28,0)
    ;
    if ((lVar5 < 0) ||
       (lVar5 = (**(code **)(DAT_0000e8c8 + 0x118))
                          (*(undefined8 *)(param_3 + 8),0xc58,param_3 + 0x138,
                           *(undefined8 *)(param_1 + 0x28),*(undefined8 *)(param_3 + 0x120),
                           CONCAT44(uVar12,8)), lVar5 < 0)) {
      *(undefined4 *)(param_3 + 0x114) = 0;
      uVar10 = 0;
    }
  }
  return uVar10;
}

