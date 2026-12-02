// rea decompile_all
// name: FUN_0000d444
// address: 0xd444
// body: available
// range: 0xd444-0xe296 inclusive
// non_contiguous: false
// provider: Ghidra 12.2 (ghidra)
// analysis_profile: b722ba9b533187cab24b8570d037a38800b27dcb998dd0477927ae67009e267f
// limitations: The session serves operations only after Ghidra reports default auto-analysis complete; incomplete analysis does not expose partial results.; Ghidra Program checkpoint mode is disabled: closing discards metadata edits; original executable bytes are unchanged. For stock ELF/PE/Mach-O on Linux/macOS, set REA_GHIDRA_CHECKPOINT_DIR to a private absolute directory before starting REA (restart MCP after changing its startup environment).; Cancelling an active Ghidra request terminates its ephemeral database and discards session annotations. The selected target remains open; the next provider query imports the original artifact again.; Default-space addresses use lowercase 0x-prefixed hexadecimal; other address spaces use <percent-encoded-space>:0x<hex>.; This session uses Ghidra 12.2. The bridge is verified against 12.1.4; other 12.x (>=12.1) builds are accepted and the observed version is reported.; Pseudocode is Ghidra decompiler output, not original source and not text-equivalent to Hopper output.; External functions and functions without an analyzable body return null; other decompiler failures remain explicit.
// pseudocode: provider-specific; not original source


ulonglong FUN_0000d444(char *param_1,longlong param_2,ulonglong param_3,byte *param_4,
                      ulonglong *param_5,ulonglong *param_6)

{
  ushort uVar1;
  bool bVar2;
  char cVar3;
  char *pcVar4;
  longlong lVar5;
  ulonglong uVar6;
  char *pcVar7;
  ulonglong *puVar8;
  char *pcVar9;
  char *pcVar10;
  uint uVar11;
  ulonglong uVar12;
  ulonglong uVar13;
  longlong lVar14;
  ulonglong uVar15;
  ulonglong uVar16;
  ulonglong uVar17;
  ulonglong uVar18;
  ulonglong *puVar19;
  bool bVar20;
  byte *local_res20;
  ulonglong local_d8;
  ulonglong local_d0;
  ulonglong local_b0;
  ulonglong local_a0;
  ulonglong local_98;
  ulonglong local_90;
  longlong local_88;
  ulonglong local_80;
  ulonglong local_78;
  undefined8 local_70;
  ulonglong local_48;
  char *local_40;
  
  local_40 = param_1;
  if ((param_3 >> 0xd & 1) == 0) {
    if (param_2 == 0) {
      return 0;
    }
  }
  else if (param_2 == 0) {
    local_40 = (char *)0x0;
  }
  local_d0 = 0;
  uVar16 = (ulonglong)(((param_3 & 0x40) != 0) + 1);
  pcVar7 = local_40 + (param_2 + -1) * uVar16;
  if ((param_3 >> 8 & 1) == 0) {
    local_88 = 1;
    local_80 = 0xff;
  }
  else {
    local_88 = 2;
    local_80 = 0xffff;
  }
  local_98 = ((longlong)((int)(char)param_4[1] << 8) | (ulonglong)*param_4) & local_80;
  pcVar10 = pcVar7;
  uVar12 = 0;
  uVar13 = uVar16;
  pcVar4 = local_40;
  if (local_98 != 0) {
    puVar19 = param_6;
    local_res20 = param_4;
    do {
      if (pcVar10 <= pcVar4) break;
      local_d8 = 0;
      uVar15 = 0;
      cVar3 = '\0';
      local_90 = 0;
      uVar12 = 1;
      local_a0 = 1;
      param_3 = (ulonglong)((uint)param_3 & 0x2140);
      bVar20 = false;
      bVar2 = false;
      local_b0 = 0;
      if (local_98 == 10) {
        local_res20 = local_res20 + local_88;
        pcVar10 = &DAT_00001424;
        local_98 = ((longlong)((int)(char)local_res20[1] << 8) | (ulonglong)*local_res20) & local_80
        ;
        if (local_98 != 0xd) {
          local_res20 = local_res20 + -local_88;
        }
      }
      else if (local_98 == 0xd) {
LAB_0000d7ec:
        local_res20 = local_res20 + local_88;
        local_98 = ((longlong)((int)(char)local_res20[1] << 8) | (ulonglong)*local_res20) & local_80
        ;
        if (local_98 == 10) {
          pcVar10 = &DAT_00001424;
        }
        else {
          pcVar10 = &DAT_00001428;
LAB_0000d835:
          local_res20 = local_res20 + -local_88;
        }
      }
      else if (local_98 == 0x25) {
        puVar8 = param_5;
LAB_0000d5a8:
        local_res20 = local_res20 + local_88;
        local_98 = ((longlong)((int)(char)local_res20[1] << 8) | (ulonglong)*local_res20) & local_80
        ;
        if (0x2d < local_98) {
          if (local_98 == 0x2e) {
            param_3 = param_3 | 0x800;
          }
          else {
            if (local_98 == 0x30) {
              if ((param_3 >> 0xb & 1) == 0) {
                param_3 = param_3 | 0x20;
              }
            }
            else {
              if (local_98 < 0x31) goto LAB_0000d768;
              if (0x39 < local_98) {
                if ((local_98 != 0x4c) && (local_98 != 0x6c)) goto LAB_0000d768;
                param_3 = param_3 | 0x10;
                goto LAB_0000d5a8;
              }
            }
            uVar15 = 0;
            local_b0 = 0;
            if (0x2f < local_98) {
              do {
                if (0x39 < local_98) break;
                local_res20 = local_res20 + local_88;
                uVar15 = (local_98 - 0x30) + uVar15 * 10;
                local_98 = ((longlong)((int)(char)local_res20[1] << 8) | (ulonglong)*local_res20) &
                           local_80;
              } while (0x2f < local_98);
              local_b0 = uVar15;
            }
            local_res20 = local_res20 + -local_88;
            uVar15 = local_b0;
            if ((param_3 >> 0xb & 1) == 0) {
              param_3 = param_3 | 0x200;
              local_d8 = local_b0;
            }
            else {
              uVar12 = local_b0;
              local_a0 = local_b0;
            }
          }
          goto LAB_0000d5a8;
        }
        if (local_98 == 0x2d) {
          param_3 = param_3 | 1;
          goto LAB_0000d5a8;
        }
        if (local_98 != 0) {
          if (local_98 == 0x20) {
            param_3 = param_3 | 4;
          }
          else if (local_98 == 0x2a) {
            if ((param_3 >> 0xb & 1) == 0) {
              param_3 = param_3 | 0x200;
              if (puVar19 == (ulonglong *)0x0) {
                local_d8 = *puVar8;
                puVar8 = puVar8 + 1;
                param_5 = puVar8;
              }
              else {
                local_d8 = *puVar19;
                puVar19 = puVar19 + 1;
                param_6 = puVar19;
              }
            }
            else {
              if (puVar19 == (ulonglong *)0x0) {
                local_a0 = *puVar8;
                puVar8 = puVar8 + 1;
                param_5 = puVar8;
              }
              else {
                local_a0 = *puVar19;
                puVar19 = puVar19 + 1;
                param_6 = puVar19;
              }
              uVar12 = local_a0;
            }
          }
          else if (local_98 == 0x2b) {
            param_3 = param_3 | 2;
          }
          else {
            if (local_98 != 0x2c) goto LAB_0000d768;
            param_3 = param_3 | 8;
          }
          goto LAB_0000d5a8;
        }
        local_res20 = local_res20 + -local_88;
        uVar12 = 0;
        local_a0 = 0;
LAB_0000d768:
        if (local_98 < 0x65) {
          uVar18 = param_3;
          if (local_98 == 100) {
LAB_0000da78:
            if ((uVar18 & 0x10) == 0) {
              if (puVar19 != (ulonglong *)0x0) {
                uVar13 = (ulonglong)(int)*puVar19;
                goto LAB_0000dabc;
              }
              uVar13 = (ulonglong)(int)*puVar8;
              param_5 = puVar8 + 1;
            }
            else if (puVar19 == (ulonglong *)0x0) {
              uVar13 = *puVar8;
              param_5 = puVar8 + 1;
            }
            else {
              uVar13 = *puVar19;
LAB_0000dabc:
              param_6 = puVar19 + 1;
            }
            cVar3 = '\0';
            if ((uVar18 & 4) != 0) {
              cVar3 = ' ';
            }
            if ((uVar18 & 2) != 0) {
              cVar3 = '+';
            }
            bVar20 = (uVar18 & 8) != 0;
            if ((char)uVar18 < '\0') {
              uVar11 = 0x10;
              bVar20 = false;
              if (((uVar18 & 0x10) == 0) && ((longlong)uVar13 < 0)) {
                uVar13 = uVar13 & 0xffffffff;
              }
            }
            else {
              uVar11 = 10;
              if (bVar20) {
                uVar18 = uVar18 & 0xffffffffffffffdf;
                uVar12 = 1;
              }
              if ((longlong)uVar13 < 0) {
                uVar13 = -uVar13;
                cVar3 = '-';
              }
            }
            pcVar10 = (char *)&local_70;
            local_70._0_1_ = '\0';
            uVar15 = uVar13;
            do {
              pcVar10 = pcVar10 + 1;
              uVar6 = uVar15 / uVar11;
              *pcVar10 = "0123456789ABCDEF<null string>"[uVar15 % (ulonglong)uVar11];
              uVar15 = uVar6;
            } while (uVar6 != 0);
            local_b0 = (longlong)pcVar10 - (longlong)&local_70;
            if (uVar13 == 0) {
              local_b0 = local_b0 & -(ulonglong)(uVar12 != 0);
            }
            pcVar10 = (char *)((longlong)&local_70 + local_b0);
            local_90 = local_b0 % 3;
            if (local_90 != 0) {
              local_90 = 3 - local_90;
            }
            if ((bVar20) && (local_b0 != 0)) {
              local_b0 = local_b0 + (local_b0 - 1) / 3;
            }
            if (cVar3 != '\0') {
              local_b0 = local_b0 + 1;
              uVar12 = uVar12 + 1;
            }
            param_3 = uVar18 | 0x1000;
            bVar2 = true;
            uVar15 = local_b0;
            uVar13 = uVar16;
            puVar19 = param_6;
            if ((uVar18 & 0x20) != 0) {
              if ((uVar18 & 1) == 0) {
                if ((uVar18 & 0x200) != 0) {
                  if ((uVar18 & 0x800) == 0) {
                    uVar12 = local_d8;
                  }
                }
              }
            }
          }
          else {
            if (local_98 != 10) {
              if (local_98 == 0xd) goto LAB_0000d7ec;
              if (local_98 == 0x53) goto LAB_0000d95f;
              if (local_98 == 0x58) goto LAB_0000da6f;
              if (local_98 == 0x61) goto LAB_0000d964;
              if (local_98 != 99) goto LAB_0000d589;
              if (puVar19 == (ulonglong *)0x0) {
                uVar1 = (ushort)*puVar8;
                param_5 = puVar8 + 1;
              }
              else {
                uVar1 = (ushort)*puVar19;
                puVar19 = puVar19 + 1;
                param_6 = puVar19;
              }
              local_78 = (ulonglong)uVar1;
              pcVar10 = (char *)&local_78;
              goto LAB_0000d591;
            }
            local_res20 = local_res20 + local_88;
            pcVar10 = &DAT_00001424;
            local_98 = ((longlong)((int)(char)local_res20[1] << 8) | (ulonglong)*local_res20) &
                       local_80;
            if (local_98 != 0xd) goto LAB_0000d835;
          }
        }
        else if (local_98 == 0x67) {
          if (puVar19 == (ulonglong *)0x0) {
            uVar18 = *puVar8;
            param_5 = puVar8 + 1;
          }
          else {
            uVar18 = *puVar19;
            puVar19 = puVar19 + 1;
            param_6 = puVar19;
          }
          if (uVar18 == 0) {
            pcVar10 = "<null guid>";
          }
          else {
            FUN_0000e298();
            pcVar10 = (char *)&local_70;
            uVar12 = local_a0;
            uVar15 = local_b0;
            uVar13 = uVar16;
          }
        }
        else {
          if (local_98 == 0x70) {
            param_3 = param_3 & 0xffffffffffffffd9 | 0x10;
LAB_0000da6f:
            param_3 = param_3 | 0x20;
LAB_0000da73:
            uVar18 = param_3 | 0x80;
            goto LAB_0000da78;
          }
          if (local_98 == 0x72) {
            if (puVar19 == (ulonglong *)0x0) {
              uVar18 = *puVar8;
              param_5 = puVar8 + 1;
            }
            else {
              uVar18 = *puVar19;
              puVar19 = puVar19 + 1;
              param_6 = puVar19;
            }
            pcVar10 = (char *)&local_70;
            if ((longlong)uVar18 < 0) {
              if ((uVar18 & 0x7fffffffffffffff) - 1 < 0x21) {
                pcVar10 = *(char **)(uVar18 * 8 + 0xcf8);
                goto LAB_0000da31;
              }
            }
            else if (uVar18 < 6) {
              pcVar10 = *(char **)(uVar18 * 8 + 0xcd0);
LAB_0000da31:
              if (pcVar10 != (char *)&local_70) goto LAB_0000ddc5;
            }
            FUN_0000e298();
          }
          else {
            if (local_98 == 0x73) {
LAB_0000d95f:
              param_3 = param_3 | 0x400;
LAB_0000d964:
              if (puVar19 == (ulonglong *)0x0) {
                pcVar10 = (char *)*puVar8;
                param_5 = puVar8 + 1;
              }
              else {
                pcVar10 = (char *)*puVar19;
                puVar19 = puVar19 + 1;
                param_6 = puVar19;
              }
              if ((ulonglong *)pcVar10 == (ulonglong *)0x0) {
                param_3 = param_3 & 0xfffffffffffffbff;
                pcVar10 = "<null string>";
              }
              if ((param_3 >> 0xb & 1) == 0) {
                uVar12 = 0;
              }
              goto LAB_0000ddc5;
            }
            if (local_98 != 0x74) {
              if (local_98 != 0x78) goto LAB_0000d589;
              goto LAB_0000da73;
            }
            if (puVar19 == (ulonglong *)0x0) {
              uVar18 = *puVar8;
              param_5 = puVar8 + 1;
            }
            else {
              uVar18 = *puVar19;
              puVar19 = puVar19 + 1;
              param_6 = puVar19;
            }
            if (uVar18 == 0) {
              pcVar10 = "<null time>";
              goto LAB_0000ddc5;
            }
            FUN_0000e298();
            pcVar10 = (char *)&local_70;
          }
          uVar15 = local_b0;
          uVar13 = uVar16;
        }
      }
      else {
LAB_0000d589:
        pcVar10 = (char *)&local_98;
LAB_0000d591:
        param_3 = param_3 | 0x400;
      }
LAB_0000ddc5:
      if ((param_3 >> 10 & 1) == 0) {
        uVar18 = 0xff;
        lVar14 = 1;
      }
      else {
        lVar14 = 2;
        uVar18 = 0xffff;
      }
      if ((param_3 >> 0xc & 1) == 0) {
        uVar15 = 0;
        puVar8 = (ulonglong *)pcVar10;
        while (((uVar15 < uVar12 || ((param_3 >> 0xb & 1) == 0)) &&
               ((uVar18 & ((longlong)((int)(char)*(byte *)((longlong)puVar8 + 1) << 8) |
                          (ulonglong)(byte)*puVar8)) != 0))) {
          uVar15 = uVar15 + 1;
          puVar8 = (ulonglong *)((longlong)puVar8 + lVar14);
        }
        local_b0 = uVar15;
      }
      else {
        lVar14 = -lVar14;
      }
      if (uVar12 < uVar15) {
        uVar12 = uVar15;
      }
      uVar11 = (uint)param_3;
      uVar6 = (ulonglong)(uVar11 & 0x201);
      local_48 = uVar6;
      pcVar9 = pcVar7;
      if (uVar6 == 0x200) {
        local_d0 = local_d0 + uVar13 * (local_d8 - uVar12);
        if ((param_3 >> 0xd == 0) && (pcVar4 != (char *)0x0)) {
          pcVar4 = FUN_0000d410(pcVar4,pcVar7,local_d8 - uVar12,0x20,uVar13);
          uVar15 = local_b0;
        }
      }
      if (bVar2) {
        if (((cVar3 != '\0') && (local_d0 = local_d0 + uVar13, param_3 >> 0xd == 0)) &&
           (pcVar4 != (char *)0x0)) {
          lVar5 = 0;
          do {
            if (pcVar7 <= pcVar4) break;
            *pcVar4 = cVar3;
            if (uVar13 != 1) {
              pcVar4[1] = '\0';
            }
            lVar5 = lVar5 + 1;
            pcVar4 = pcVar4 + uVar13;
          } while (lVar5 < 1);
        }
        local_d0 = local_d0 + uVar13 * (uVar12 - uVar15);
        uVar17 = (ulonglong)(uVar11 & 0x2000);
        if (((param_3 & 0x2000) == 0) && (pcVar4 != (char *)0x0)) {
          pcVar4 = FUN_0000d410(pcVar4,pcVar7,uVar12 - uVar15,(ulonglong)((uVar11 & 0x2000) + 0x30),
                                uVar16);
        }
      }
      else {
        local_d0 = local_d0 + uVar13 * (uVar12 - uVar15);
        uVar17 = (ulonglong)(uVar11 & 0x2000);
        if (((param_3 & 0x2000) == 0) && (pcVar4 != (char *)0x0)) {
          pcVar4 = FUN_0000d410(pcVar4,pcVar9,uVar12 - uVar15,(ulonglong)((uVar11 & 0x2000) + 0x20),
                                uVar16);
        }
        if (((cVar3 != '\0') && (local_d0 = local_d0 + uVar16, uVar17 == 0)) &&
           (pcVar4 != (char *)0x0)) {
          lVar5 = 0;
          do {
            if (pcVar7 <= pcVar4) break;
            *pcVar4 = cVar3;
            if (uVar16 != 1) {
              pcVar4[1] = '\0';
            }
            lVar5 = lVar5 + 1;
            pcVar4 = pcVar4 + uVar16;
          } while (lVar5 < 1);
        }
      }
      if ((cVar3 != '\0') < local_b0) {
        uVar13 = local_90;
        uVar15 = (ulonglong)(cVar3 != '\0');
        do {
          local_d0 = local_d0 + uVar16;
          uVar6 = ((longlong)((int)(char)*(byte *)((longlong)pcVar10 + 1) << 8) |
                  (ulonglong)(byte)*(ulonglong *)pcVar10) & uVar18;
          if ((uVar17 == 0) && (pcVar4 != (char *)0x0)) {
            lVar5 = 0;
            do {
              if (pcVar7 <= pcVar4) break;
              *pcVar4 = (char)uVar6;
              if (uVar16 != 1) {
                pcVar4[1] = (char)(uVar6 >> 8);
              }
              lVar5 = lVar5 + 1;
              pcVar4 = pcVar4 + uVar16;
            } while (lVar5 < 1);
          }
          pcVar10 = (char *)((longlong)pcVar10 + lVar14);
          uVar6 = uVar15 + 1;
          if ((bVar20) && (uVar13 = uVar13 + 1, uVar13 == 3)) {
            uVar6 = uVar15 + 2;
            uVar13 = 0;
            if (local_b0 <= uVar6) break;
            local_d0 = local_d0 + uVar16;
            if ((uVar17 == 0) && (pcVar4 != (char *)0x0)) {
              lVar5 = 0;
              do {
                if (pcVar7 <= pcVar4) break;
                *pcVar4 = ',';
                if (uVar16 != 1) {
                  pcVar4[1] = '\0';
                }
                lVar5 = lVar5 + 1;
                pcVar4 = pcVar4 + uVar16;
              } while (lVar5 < 1);
            }
          }
          uVar15 = uVar6;
        } while (uVar6 < local_b0);
        uVar6 = local_48;
        puVar19 = param_6;
      }
      if (uVar6 == 0x201) {
        local_d0 = local_d0 + uVar16 * (local_d8 - uVar12);
        pcVar10 = pcVar7;
        uVar13 = uVar16;
        if (uVar17 == 0) {
          if (pcVar4 != (char *)0x0) {
            pcVar4 = FUN_0000d410(pcVar4,pcVar7,local_d8 - uVar12,0x20,uVar16);
          }
        }
      }
      else {
        pcVar10 = pcVar7;
        uVar13 = uVar16;
      }
      local_res20 = local_res20 + local_88;
      local_98 = ((longlong)((int)(char)local_res20[1] << 8) | (ulonglong)*local_res20) & local_80;
    } while (local_98 != 0);
    uVar12 = local_d0;
  }
  if ((param_3 >> 0xd & 1) == 0) {
    lVar14 = 0;
    pcVar7 = pcVar4;
    do {
      if (pcVar10 + uVar13 <= pcVar7) break;
      *pcVar7 = '\0';
      if (uVar13 != 1) {
        pcVar7[1] = '\0';
      }
      lVar14 = lVar14 + 1;
      pcVar7 = pcVar7 + uVar13;
    } while (lVar14 < 1);
    uVar12 = ((longlong)pcVar4 - (longlong)local_40) / (longlong)uVar13;
  }
  else {
    uVar12 = uVar12 / uVar13;
  }
  return uVar12;
}

