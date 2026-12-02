// rea decompile_all
// name: FUN_000099c4
// address: 0x99c4
// body: available
// range: 0x99c4-0x9bd6 inclusive
// non_contiguous: false
// provider: Ghidra 12.2 (ghidra)
// analysis_profile: b722ba9b533187cab24b8570d037a38800b27dcb998dd0477927ae67009e267f
// limitations: The session serves operations only after Ghidra reports default auto-analysis complete; incomplete analysis does not expose partial results.; Ghidra Program checkpoint mode is disabled: closing discards metadata edits; original executable bytes are unchanged. For stock ELF/PE/Mach-O on Linux/macOS, set REA_GHIDRA_CHECKPOINT_DIR to a private absolute directory before starting REA (restart MCP after changing its startup environment).; Cancelling an active Ghidra request terminates its ephemeral database and discards session annotations. The selected target remains open; the next provider query imports the original artifact again.; Default-space addresses use lowercase 0x-prefixed hexadecimal; other address spaces use <percent-encoded-space>:0x<hex>.; This session uses Ghidra 12.2. The bridge is verified against 12.1.4; other 12.x (>=12.1) builds are accepted and the observed version is reported.; Pseudocode is Ghidra decompiler output, not original source and not text-equivalent to Hopper output.; External functions and functions without an analyzable body return null; other decompiler failures remain explicit.
// pseudocode: provider-specific; not original source


ulonglong FUN_000099c4(longlong param_1,ushort *param_2)

{
  ulonglong uVar1;
  ulonglong uVar2;
  ushort *puVar3;
  ulonglong uVar4;
  undefined4 *puVar5;
  longlong lVar6;
  ushort *puVar7;
  longlong lVar8;
  ushort uVar9;
  ushort uVar10;
  ushort uVar11;
  ushort *local_res8;
  
  puVar3 = (ushort *)(param_1 + 0x168);
  local_res8 = (ushort *)0x0;
  uVar4 = 0;
  uVar10 = 0;
  uVar11 = 0;
  uVar9 = 0;
  puVar7 = (ushort *)0x0;
  if (*puVar3 != 0) {
    lVar6 = param_1;
    do {
      uVar1 = FUN_00009cc8(puVar3,param_2,param_1);
      if ((int)uVar1 != 0) {
        if (uVar10 <= *(ushort *)(lVar6 + 0x16a)) {
          if (uVar11 <= *(ushort *)(lVar6 + 0x16e)) {
            puVar7 = puVar3;
            uVar4 = uVar1 & 0xffffffff;
            uVar10 = *(ushort *)(lVar6 + 0x16a);
            uVar11 = *(ushort *)(lVar6 + 0x16e);
          }
        }
      }
      uVar9 = uVar9 + 1;
      lVar6 = (ulonglong)uVar9 * 0x1c + param_1;
      puVar3 = (ushort *)(lVar6 + 0x168);
    } while (*puVar3 != 0);
    if ((int)uVar4 != 0) {
      puVar5 = (undefined4 *)(param_1 + 0x14c);
      lVar8 = 7;
      lVar6 = (longlong)puVar7 - (longlong)puVar5;
      do {
        *puVar5 = *(undefined4 *)(lVar6 + (longlong)puVar5);
        puVar5 = puVar5 + 1;
        lVar8 = lVar8 + -1;
      } while (lVar8 != 0);
      goto LAB_00009bc2;
    }
  }
  puVar3 = (ushort *)0x0;
  uVar9 = 0;
  uVar11 = 0;
  uVar10 = uVar9;
  if (*(short *)(param_1 + 500) != 0) {
    do {
      if (0xb < uVar9) break;
      if ((*(char *)(param_1 + 0x2b4) == '\x01') ||
         (*(ushort *)(param_1 + 500 + (ulonglong)uVar9 * 8) < 0x578)) {
        uVar1 = (ulonglong)uVar9;
        puVar3 = (ushort *)(param_1 + 500 + uVar1 * 8);
        puVar7 = FUN_00009bd8(*puVar3,*(ushort *)(param_1 + 0x1f6 + uVar1 * 8),
                              *(char *)(param_1 + 0x1f8 + uVar1 * 8));
        if ((puVar7 == (ushort *)0x0) ||
           (((uVar2 = FUN_00009cc8(puVar7,param_2,param_1), (int)uVar2 == 0 ||
             (*(ushort *)(param_1 + 0x16a + uVar1 * 0x1c) < uVar10)) ||
            (*(ushort *)(param_1 + 0x16e + uVar1 * 0x1c) < uVar11)))) {
          puVar3 = local_res8;
        }
        else {
          uVar10 = puVar7[1];
          uVar11 = puVar7[3];
          uVar4 = uVar2 & 0xffffffff;
          local_res8 = puVar3;
        }
      }
      uVar9 = uVar9 + 1;
    } while (*(short *)(param_1 + 500 + (ulonglong)uVar9 * 8) != 0);
    if ((int)uVar4 != 0) {
      puVar3 = FUN_00009bd8(*puVar3,puVar3[1],(char)puVar3[2]);
      puVar5 = (undefined4 *)(param_1 + 0x14c);
      lVar8 = 7;
      lVar6 = (longlong)puVar3 - (longlong)puVar5;
      do {
        *puVar5 = *(undefined4 *)(lVar6 + (longlong)puVar5);
        puVar5 = puVar5 + 1;
        lVar8 = lVar8 + -1;
      } while (lVar8 != 0);
      goto LAB_00009bc2;
    }
  }
  uVar4 = 0;
LAB_00009bc2:
  return uVar4;
}

