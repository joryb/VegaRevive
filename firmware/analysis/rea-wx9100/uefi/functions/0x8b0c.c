// rea decompile_all
// name: FUN_00008b0c
// address: 0x8b0c
// body: available
// range: 0x8b0c-0x9074 inclusive
// non_contiguous: false
// provider: Ghidra 12.2 (ghidra)
// analysis_profile: b722ba9b533187cab24b8570d037a38800b27dcb998dd0477927ae67009e267f
// limitations: The session serves operations only after Ghidra reports default auto-analysis complete; incomplete analysis does not expose partial results.; Ghidra Program checkpoint mode is disabled: closing discards metadata edits; original executable bytes are unchanged. For stock ELF/PE/Mach-O on Linux/macOS, set REA_GHIDRA_CHECKPOINT_DIR to a private absolute directory before starting REA (restart MCP after changing its startup environment).; Cancelling an active Ghidra request terminates its ephemeral database and discards session annotations. The selected target remains open; the next provider query imports the original artifact again.; Default-space addresses use lowercase 0x-prefixed hexadecimal; other address spaces use <percent-encoded-space>:0x<hex>.; This session uses Ghidra 12.2. The bridge is verified against 12.1.4; other 12.x (>=12.1) builds are accepted and the observed version is reported.; Pseudocode is Ghidra decompiler output, not original source and not text-equivalent to Hopper output.; External functions and functions without an analyzable body return null; other decompiler failures remain explicit.
// pseudocode: provider-specific; not original source


undefined8
FUN_00008b0c(longlong param_1,uint *param_2,uint param_3,longlong param_4,ulonglong param_5,
            longlong param_6,ulonglong param_7,ulonglong param_8,longlong param_9,longlong param_10)

{
  longlong lVar1;
  byte bVar2;
  byte bVar3;
  byte bVar4;
  byte bVar5;
  byte bVar6;
  byte bVar7;
  byte bVar8;
  ushort uVar9;
  int iVar10;
  uint uVar11;
  undefined8 uVar12;
  ulonglong uVar13;
  int iVar14;
  int iVar15;
  ulonglong uVar16;
  int iVar17;
  uint uVar18;
  uint uVar19;
  uint uVar20;
  uint uVar21;
  longlong lVar22;
  int iVar23;
  uint local_res8;
  longlong local_68;
  int local_58 [3];
  undefined4 local_4c;
  int local_48;
  undefined1 local_44;
  undefined1 local_43;
  
  local_68 = 0;
  lVar1 = param_1 + -0x28;
  uVar9 = *(ushort *)(param_1 + 0x78);
  if (((param_3 < 4) && (param_8 != 0)) && (param_9 != 0)) {
    if (*(int *)(param_1 + 0x74) != -1) {
      uVar16 = param_7;
      lVar22 = param_6;
      if (param_3 == 1) {
        uVar16 = param_5;
        lVar22 = param_4;
      }
      if (((ulonglong)uVar9 < lVar22 + param_8) ||
         ((ulonglong)*(ushort *)(param_1 + 0x7a) < uVar16 + param_9)) goto LAB_00008ba8;
      if (param_10 == 0) {
        param_10 = param_8 << 2;
      }
      if ((param_3 == 3) ||
         (local_68 = FUN_0000e2bc(4,(*(uint *)(param_1 + 0xac) >> 3) * param_8), local_68 != 0)) {
        uVar12 = (**(code **)(DAT_0000e8c8 + 0x18))(0x10);
        uVar18 = 0;
        iVar15 = (int)param_8;
        iVar17 = (int)param_7;
        if (param_3 == 0) {
          if ((param_6 == 0) && (param_8 == uVar9)) {
            local_58[0] = 0;
            FUN_0000e760(local_58 + 1,0,0x14);
            iVar15 = (uint)*(ushort *)(param_1 + 0x78) + *(int *)(param_1 + 0xe0);
            FUN_0000840c(local_58,(uint *)(local_58 + 1));
            local_58[0] = local_58[0] + 0x1700;
            FUN_0000a3ec(0x1700,*param_2);
            local_4c = 0;
            local_58[2] = iVar15 * iVar17 * 4;
            local_48 = iVar15 * (int)param_9 * 4;
            FUN_0000a2d4(local_58,'\0');
          }
          else {
            uVar21 = 0;
            uVar11 = 1;
            if (*(byte *)(param_1 + 0x8a) != 0) {
              uVar16 = (ulonglong)*(byte *)(param_1 + 0x8a);
              do {
                uVar21 = uVar21 | uVar11;
                uVar11 = uVar11 * 2;
                uVar16 = uVar16 - 1;
              } while (uVar16 != 0);
            }
            uVar20 = 0;
            uVar11 = 1;
            if (*(byte *)(param_1 + 0x84) != 0) {
              uVar16 = (ulonglong)*(byte *)(param_1 + 0x84);
              do {
                uVar20 = uVar20 | uVar11;
                uVar11 = uVar11 * 2;
                uVar16 = uVar16 - 1;
              } while (uVar16 != 0);
            }
            uVar19 = 0;
            uVar11 = 1;
            if (*(byte *)(param_1 + 0x86) != 0) {
              uVar16 = (ulonglong)*(byte *)(param_1 + 0x86);
              do {
                uVar19 = uVar19 | uVar11;
                uVar11 = uVar11 * 2;
                uVar16 = uVar16 - 1;
              } while (uVar16 != 0);
            }
            uVar11 = 1;
            if (*(byte *)(param_1 + 0x88) != 0) {
              uVar16 = (ulonglong)*(byte *)(param_1 + 0x88);
              do {
                uVar18 = uVar18 | uVar11;
                uVar11 = uVar11 * 2;
                uVar16 = uVar16 - 1;
              } while (uVar16 != 0);
            }
            bVar2 = *(byte *)(param_1 + 0x87);
            bVar3 = *(byte *)((longlong)param_2 + 1);
            bVar4 = *(byte *)((longlong)param_2 + 2);
            bVar5 = *(byte *)(param_1 + 0x85);
            bVar6 = *(byte *)(param_1 + 0x8b);
            bVar7 = *(byte *)((longlong)param_2 + 3);
            uVar11 = *param_2;
            bVar8 = *(byte *)(param_1 + 0x89);
            uVar16 = 0;
            if (param_8 != 0) {
              do {
                uVar13 = *(uint *)(param_1 + 0xac) * uVar16;
                uVar16 = uVar16 + 1;
                *(uint *)((uVar13 >> 3) + local_68) =
                     ((uint)bVar3 & uVar19 & 0xff) << (bVar2 & 0x1f) |
                     ((uint)bVar4 & uVar20 & 0xff) << (bVar5 & 0x1f) |
                     ((uint)bVar7 & uVar21 & 0xff) << (bVar6 & 0x1f) |
                     (uVar18 & 0xff & (uint)(byte)uVar11) << (bVar8 & 0x1f);
              } while (uVar16 < param_8);
            }
            uVar16 = param_7 + param_9;
            for (; param_7 < uVar16; param_7 = param_7 + 1) {
              uVar18 = *(uint *)(param_1 + 0xac) >> 3;
              FUN_00004f6c(lVar1,local_68,
                           ((*(int *)(param_1 + 0xe0) + (uint)uVar9) * (int)param_7 + (int)param_6)
                           * uVar18,0,uVar18 * iVar15,'\0');
            }
          }
        }
        else {
          iVar23 = (int)param_4;
          iVar10 = (int)param_5;
          local_res8 = (uint)uVar9;
          if (param_3 == 1) {
            uVar16 = param_7 + param_9;
            if (param_7 < uVar16) {
              lVar22 = (longlong)param_2 + param_6 * 4 + param_7 * param_10;
              do {
                uVar18 = *(uint *)(param_1 + 0xac) >> 3;
                FUN_00004f6c(lVar1,lVar22,
                             (((iVar10 - iVar17) + (int)param_7) *
                              (*(int *)(param_1 + 0xe0) + local_res8) + iVar23) * uVar18,0,
                             iVar15 * uVar18,'\x01');
                param_7 = param_7 + 1;
                lVar22 = lVar22 + param_10;
              } while (param_7 < uVar16);
            }
          }
          else if (param_3 == 2) {
            uVar16 = param_5 + param_9;
            if (param_5 < uVar16) {
              lVar22 = (longlong)param_2 + param_4 * 4 + param_5 * param_10;
              do {
                uVar18 = *(uint *)(param_1 + 0xac) >> 3;
                FUN_00004f6c(lVar1,lVar22,
                             (((iVar17 - iVar10) + (int)param_5) *
                              (*(int *)(param_1 + 0xe0) + (uint)uVar9) + (int)param_6) * uVar18,0,
                             uVar18 * iVar15,'\0');
                param_5 = param_5 + 1;
                lVar22 = lVar22 + param_10;
              } while (param_5 < uVar16);
            }
          }
          else if (param_3 == 3) {
            if (param_5 < param_7) {
              uVar16 = (param_7 - 1) + param_9;
              if (param_7 <= uVar16) {
                iVar17 = (int)uVar16;
                do {
                  iVar14 = local_res8 + *(int *)(param_1 + 0xe0);
                  uVar18 = *(uint *)(param_1 + 0xac) >> 3;
                  local_58[1] = 0;
                  local_4c = 0;
                  local_43 = 0;
                  local_44 = 0;
                  local_58[0] = ((((iVar10 + -1 + (int)param_9) - iVar17) + (int)uVar16) * iVar14 +
                                iVar23) * uVar18;
                  local_58[2] = (iVar14 * (int)uVar16 + (int)param_6) * uVar18;
                  local_48 = uVar18 * iVar15;
                  FUN_0000a2d4(local_58,'\x01');
                  uVar16 = uVar16 - 1;
                } while (param_7 <= uVar16);
              }
            }
            else {
              uVar16 = param_7 + param_9;
              if (param_7 < uVar16) {
                do {
                  iVar14 = local_res8 + *(int *)(param_1 + 0xe0);
                  uVar18 = *(uint *)(param_1 + 0xac) >> 3;
                  local_58[1] = 0;
                  local_4c = 0;
                  local_43 = 0;
                  local_44 = 0;
                  local_58[0] = (((iVar10 - iVar17) + (int)param_7) * iVar14 + iVar23) * uVar18;
                  local_58[2] = (iVar14 * (int)param_7 + (int)param_6) * uVar18;
                  local_48 = uVar18 * iVar15;
                  FUN_0000a2d4(local_58,'\x01');
                  param_7 = param_7 + 1;
                } while (param_7 < uVar16);
              }
            }
          }
        }
        (**(code **)(DAT_0000e8c8 + 0x20))(uVar12);
        if (local_68 != 0) {
          (**(code **)(DAT_0000e8c8 + 0x48))(local_68);
        }
        return 0;
      }
    }
    uVar12 = 0x8000000000000007;
  }
  else {
LAB_00008ba8:
    uVar12 = 0x8000000000000002;
  }
  return uVar12;
}

