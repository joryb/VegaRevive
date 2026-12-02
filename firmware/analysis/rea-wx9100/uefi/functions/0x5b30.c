// rea decompile_all
// name: FUN_00005b30
// address: 0x5b30
// body: available
// range: 0x5b30-0x5dd8 inclusive
// non_contiguous: false
// provider: Ghidra 12.2 (ghidra)
// analysis_profile: b722ba9b533187cab24b8570d037a38800b27dcb998dd0477927ae67009e267f
// limitations: The session serves operations only after Ghidra reports default auto-analysis complete; incomplete analysis does not expose partial results.; Ghidra Program checkpoint mode is disabled: closing discards metadata edits; original executable bytes are unchanged. For stock ELF/PE/Mach-O on Linux/macOS, set REA_GHIDRA_CHECKPOINT_DIR to a private absolute directory before starting REA (restart MCP after changing its startup environment).; Cancelling an active Ghidra request terminates its ephemeral database and discards session annotations. The selected target remains open; the next provider query imports the original artifact again.; Default-space addresses use lowercase 0x-prefixed hexadecimal; other address spaces use <percent-encoded-space>:0x<hex>.; This session uses Ghidra 12.2. The bridge is verified against 12.1.4; other 12.x (>=12.1) builds are accepted and the observed version is reported.; Pseudocode is Ghidra decompiler output, not original source and not text-equivalent to Hopper output.; External functions and functions without an analyzable body return null; other decompiler failures remain explicit.
// pseudocode: provider-specific; not original source


void FUN_00005b30(longlong param_1,longlong param_2)

{
  ushort uVar1;
  ulonglong uVar2;
  ushort uVar3;
  longlong lVar4;
  ushort *puVar5;
  byte bVar6;
  ushort *puVar7;
  byte bVar8;
  ushort *puVar9;
  ushort *puVar10;
  longlong lVar11;
  ushort *puVar12;
  longlong lVar13;
  ushort uVar14;
  ushort local_68 [24];
  
  local_68[8] = 800;
  lVar13 = 4;
  local_68[9] = 600;
  local_68[0xc] = 0x400;
  local_68[0xd] = 0x300;
  local_68[0x11] = 0x400;
  local_68[0xf] = 0x800;
  local_68[0x10] = 0x500;
  local_68[0] = 0x10;
  local_68[0x12] = 0x4b;
  local_68[0x13] = 0x100;
  bVar6 = 0;
  local_68[0x14] = 0x280;
  local_68[10] = 0x3c;
  local_68[0x15] = 0x1e0;
  local_68[0xb] = 1;
  local_68[0x17] = 0x20;
  local_68[0xe] = 0x3c;
  uVar14 = *(byte *)(param_1 + 0x82) + 0x80;
  local_68[0x16] = 0x3c;
  local_68[1] = 10;
  local_68[2] = 4;
  puVar12 = (ushort *)((ulonglong)uVar14 + param_1);
  local_68[3] = 3;
  local_68[4] = 5;
  local_68[5] = 4;
  puVar5 = (ushort *)(param_2 + 0x168);
  local_68[6] = 0x10;
  puVar7 = (ushort *)(param_1 + 0x26);
  lVar11 = 8;
  local_68[7] = 9;
  puVar10 = (ushort *)(param_2 + 500);
  do {
    uVar1 = *puVar7;
    puVar9 = puVar10;
    if ((uVar1 & 0xff) != 1) {
      uVar2 = (ulonglong)(byte)(uVar1 >> 0xe);
      uVar3 = ((uVar1 & 0xff) + 0x1f) * 8;
      *puVar10 = uVar3;
      puVar10[2] = (uVar1 >> 8 & 0x3f) + 0x3c;
      puVar9 = puVar10 + 4;
      puVar10[1] = (ushort)(((uint)local_68[uVar2 * 2 + 1] * (uint)uVar3) /
                           (uint)local_68[uVar2 * 2]);
    }
    puVar7 = puVar7 + 1;
    lVar11 = lVar11 + -1;
    puVar10 = puVar9;
  } while (lVar11 != 0);
  puVar7 = local_68 + 8;
  lVar11 = 4;
  do {
    lVar4 = lVar11;
    puVar10 = puVar9;
    if ((*(ushort *)(param_1 + 0x23) & puVar7[3]) != 0) {
      *puVar9 = *puVar7;
      puVar10 = puVar9 + 4;
      puVar9[1] = puVar7[1];
      puVar9[2] = puVar7[2];
    }
    puVar7 = puVar7 + 4;
    lVar11 = lVar4 + -1;
    puVar9 = puVar10;
  } while (lVar11 != 0);
  puVar7 = (ushort *)(param_1 + 0x36);
  uVar2 = (ulonglong)((int)lVar4 + 0x11);
  do {
    if (*puVar7 != 0) {
      FUN_00005ddc(puVar7,puVar5);
      puVar5 = puVar5 + 0xe;
      bVar6 = bVar6 + 1;
      uVar2 = 0x12;
    }
    puVar7 = (ushort *)((longlong)puVar7 + uVar2);
    lVar13 = lVar13 + -1;
  } while (lVar13 != 0);
  if (*(ushort *)(param_1 + 0x12) < 0x401) {
    *(undefined1 *)(param_2 + 0x2b5) = 0;
  }
  else {
    *(byte *)(param_2 + 0x2b5) = *(byte *)(param_1 + 0x14) >> 4 & 7;
  }
  if (((*(char *)(param_1 + 0x7e) != '\0') && (*(char *)(param_1 + 0x80) == '\x02')) &&
     (3 < *(byte *)(param_1 + 0x82))) {
    bVar8 = 0;
    do {
      if (*puVar12 != 0) {
        FUN_00005ddc(puVar12,puVar5);
        if ((puVar5[0xc] & 0x80) == 0) {
          bVar6 = bVar6 + 1;
          puVar5 = puVar5 + 0xe;
          if (3 < bVar6) {
            return;
          }
        }
        else {
          *puVar5 = 0;
          puVar5[1] = 0;
        }
      }
      uVar14 = uVar14 + 0x12;
      if (0xee < uVar14) {
        return;
      }
      bVar8 = bVar8 + 1;
      puVar12 = puVar12 + 9;
    } while (bVar8 < 4);
  }
  return;
}

