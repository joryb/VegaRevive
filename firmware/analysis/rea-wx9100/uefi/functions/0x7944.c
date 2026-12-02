// rea decompile_all
// name: FUN_00007944
// address: 0x7944
// body: available
// range: 0x7944-0x7baf inclusive
// non_contiguous: false
// provider: Ghidra 12.2 (ghidra)
// analysis_profile: b722ba9b533187cab24b8570d037a38800b27dcb998dd0477927ae67009e267f
// limitations: The session serves operations only after Ghidra reports default auto-analysis complete; incomplete analysis does not expose partial results.; Ghidra Program checkpoint mode is disabled: closing discards metadata edits; original executable bytes are unchanged. For stock ELF/PE/Mach-O on Linux/macOS, set REA_GHIDRA_CHECKPOINT_DIR to a private absolute directory before starting REA (restart MCP after changing its startup environment).; Cancelling an active Ghidra request terminates its ephemeral database and discards session annotations. The selected target remains open; the next provider query imports the original artifact again.; Default-space addresses use lowercase 0x-prefixed hexadecimal; other address spaces use <percent-encoded-space>:0x<hex>.; This session uses Ghidra 12.2. The bridge is verified against 12.1.4; other 12.x (>=12.1) builds are accepted and the observed version is reported.; Pseudocode is Ghidra decompiler output, not original source and not text-equivalent to Hopper output.; External functions and functions without an analyzable body return null; other decompiler failures remain explicit.
// pseudocode: provider-specific; not original source


void FUN_00007944(longlong param_1)

{
  ushort uVar1;
  longlong lVar2;
  ulonglong uVar3;
  char *pcVar4;
  longlong lVar5;
  longlong lVar6;
  ulonglong uVar7;
  ushort uVar8;
  ushort *puVar9;
  ushort uVar10;
  byte bVar11;
  ulonglong uVar12;
  ushort uVar13;
  ulonglong uVar14;
  ushort local_38 [8];
  
  uVar7 = 0;
  uVar14 = 0xff;
  uVar8 = 0;
  local_38[0] = 8;
  local_38[6] = 0;
  local_38[1] = 0x80;
  local_38[2] = 0x200;
  local_38[3] = 0x400;
  local_38[4] = 0x800;
  local_38[5] = 0x40;
  lVar2 = FUN_00007d44(0x16);
  uVar12 = uVar7 & 0xff;
  puVar9 = (ushort *)(lVar2 + 8);
  if ((byte)uVar7 < *(byte *)(lVar2 + 6)) {
    do {
      uVar13 = *puVar9;
      if ((uVar13 & 0x7000) == 0x3000) {
        if ((char)uVar13 == '\x15') {
          uVar3 = (ulonglong)(ushort)((uVar13 >> 8 & 7) - 1);
          lVar6 = uVar3 * 0x10;
          uVar1 = *(ushort *)(lVar6 + 0x14 + param_1);
          puVar9[6] = uVar1;
          uVar10 = (ushort)uVar7;
          if (uVar1 == uVar10) {
            *puVar9 = uVar10;
          }
          else if (uVar1 == 0xffff) {
            *puVar9 = uVar10;
            puVar9[6] = uVar10;
          }
          else {
            uVar8 = uVar8 | uVar1;
            if (((puVar9[3] != uVar10) &&
                (uVar1 = *(ushort *)(lVar6 + 0x1c + param_1), puVar9[3] = uVar1, uVar1 != uVar10))
               && (puVar9[5] != uVar10)) {
              FUN_00007c60(uVar13,param_1,puVar9[5]);
            }
            uVar1 = FUN_00007bb0(uVar13,param_1,puVar9[2]);
            *puVar9 = uVar1;
            FUN_00007c60(uVar13,param_1,puVar9[1]);
            pcVar4 = FUN_00007704(puVar9[4],'\x14');
            uVar7 = 0;
            if (pcVar4 != (char *)0x0) {
              lVar6 = (uVar3 + 2) * 0x10;
              if ((*(byte *)(lVar6 + param_1) & 1) != 0) {
                *(uint *)(pcVar4 + 2) = *(uint *)(pcVar4 + 2) & 0xfffffffd;
              }
              if ((*(byte *)(lVar6 + param_1) & 0x80) != 0) {
                *(uint *)(pcVar4 + 2) = *(uint *)(pcVar4 + 2) & 0xfffffff7;
              }
              if ((*(ushort *)(lVar6 + param_1) & 0x100) != 0) {
                *(uint *)(pcVar4 + 2) = *(uint *)(pcVar4 + 2) | 0x100;
              }
              if ((*(ushort *)(lVar6 + param_1) & 0x200) != 0) {
                *(uint *)(pcVar4 + 2) = *(uint *)(pcVar4 + 2) & 0xfffffffb;
              }
            }
          }
        }
        else {
          uVar14 = uVar12;
        }
      }
      bVar11 = (char)uVar12 + 1;
      uVar12 = (ulonglong)bVar11;
      puVar9 = puVar9 + 8;
    } while (bVar11 < *(byte *)(lVar2 + 6));
    uVar13 = 8;
    if ((char)uVar14 != -1) {
      uVar7 = uVar7 & 0xff;
      lVar6 = uVar14 * 2;
      uVar1 = *(ushort *)(lVar2 + 0x14 + uVar14 * 0x10);
      if ((uVar8 & uVar1) == 0) {
        lVar2 = FUN_00007d44(0x16);
        if (*(byte *)(lVar2 + 3) < 4) {
          return;
        }
        *(ushort *)(lVar2 + 4) = uVar1 | uVar8;
        return;
      }
      do {
        if ((uVar8 & uVar13) == 0) {
          uVar13 = local_38[uVar7];
          uVar8 = uVar8 | uVar13;
          lVar5 = FUN_00007d44(0x16);
          if (3 < *(byte *)(lVar5 + 3)) {
            *(ushort *)(lVar5 + 4) = uVar8;
          }
          *(ushort *)(lVar2 + 0x14 + lVar6 * 8) = uVar13;
          break;
        }
        uVar7 = (ulonglong)(byte)((char)uVar7 + 1);
        uVar13 = local_38[uVar7];
      } while (uVar13 != 0);
      if ((*(ushort *)(lVar2 + 0x14 + lVar6 * 8) & uVar8) != 0) {
        return;
      }
    }
  }
  lVar2 = FUN_00007d44(0x16);
  if (3 < *(byte *)(lVar2 + 3)) {
    *(ushort *)(lVar2 + 4) = uVar8;
  }
  return;
}

