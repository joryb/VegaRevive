// rea decompile_all
// name: FUN_00006abc
// address: 0x6abc
// body: available
// range: 0x6abc-0x6c9a inclusive
// non_contiguous: false
// provider: Ghidra 12.2 (ghidra)
// analysis_profile: b722ba9b533187cab24b8570d037a38800b27dcb998dd0477927ae67009e267f
// limitations: The session serves operations only after Ghidra reports default auto-analysis complete; incomplete analysis does not expose partial results.; Ghidra Program checkpoint mode is disabled: closing discards metadata edits; original executable bytes are unchanged. For stock ELF/PE/Mach-O on Linux/macOS, set REA_GHIDRA_CHECKPOINT_DIR to a private absolute directory before starting REA (restart MCP after changing its startup environment).; Cancelling an active Ghidra request terminates its ephemeral database and discards session annotations. The selected target remains open; the next provider query imports the original artifact again.; Default-space addresses use lowercase 0x-prefixed hexadecimal; other address spaces use <percent-encoded-space>:0x<hex>.; This session uses Ghidra 12.2. The bridge is verified against 12.1.4; other 12.x (>=12.1) builds are accepted and the observed version is reported.; Pseudocode is Ghidra decompiler output, not original source and not text-equivalent to Hopper output.; External functions and functions without an analyzable body return null; other decompiler failures remain explicit.
// pseudocode: provider-specific; not original source


void FUN_00006abc(undefined8 *param_1,ulonglong *param_2)

{
  longlong lVar1;
  ulonglong uVar2;
  longlong *plVar3;
  uint *puVar4;
  ulonglong uVar5;
  longlong lVar6;
  ulonglong uVar7;
  longlong lVar8;
  ulonglong uVar9;
  int *piVar10;
  int *local_res8;
  
  uVar5 = 0;
  uVar7 = *(ulonglong *)(DAT_0000e8c0 + 0x68);
  lVar6 = 0;
  uVar2 = 0;
  lVar8 = 0;
  if (uVar7 != 0) {
    plVar3 = *(longlong **)(DAT_0000e8c0 + 0x70);
    do {
      if ((*plVar3 == 0x11d3e4f18868e871) && (plVar3[1] == -0x7e77c3387fffdd44)) {
        lVar8 = (*(longlong **)(DAT_0000e8c0 + 0x70))[uVar2 * 3 + 2];
        break;
      }
      uVar2 = uVar2 + 1;
      plVar3 = plVar3 + 3;
    } while (uVar2 < uVar7);
  }
  uVar2 = 0;
  piVar10 = (int *)0x0;
  if (uVar7 != 0) {
    plVar3 = *(longlong **)(DAT_0000e8c0 + 0x70);
    do {
      if (((*plVar3 == 0x11d3e4f18868e871) && (plVar3[1] == -0x7e77c3387fffdd44)) ||
         ((*plVar3 == 0x11d3e4f18868e871 && (plVar3[1] == -0x7e77c3387fffdd44)))) {
        lVar1 = (*(longlong **)(DAT_0000e8c0 + 0x70))[uVar2 * 3 + 2];
        if (lVar1 != 0) {
          uVar7 = (ulonglong)*(uint *)(lVar1 + 0x10);
          if ((*(byte *)(lVar1 + 0xf) < 2) || (lVar6 = *(longlong *)(lVar1 + 0x18), lVar6 == -1))
          goto LAB_00006c05;
          goto LAB_00006b95;
        }
        break;
      }
      uVar2 = uVar2 + 1;
      plVar3 = plVar3 + 3;
    } while (uVar2 < uVar7);
  }
  if (lVar8 != 0) {
    uVar7 = (ulonglong)*(uint *)(lVar8 + 0x10);
LAB_00006b95:
    if (lVar6 != 0) {
      DAT_0000e8a8 = lVar6 + 10;
      uVar2 = 0;
      DAT_0000e8b0 = lVar6 + 0x10;
      lVar8 = lVar6 + 0x24;
      uVar9 = (ulonglong)*(uint *)(lVar6 + 4) - 0x24 >> 3 & 0xffffffff;
      if (uVar9 != 0) {
        do {
          (**(code **)(DAT_0000e8c8 + 0x160))(&local_res8,lVar8,8);
          if ((local_res8 != (int *)0x0) && (*local_res8 == 0x54434656)) {
            uVar5 = uVar2;
            piVar10 = local_res8;
            goto LAB_00006c78;
          }
          uVar2 = uVar2 + 1;
          lVar8 = lVar8 + 8;
        } while (uVar2 < uVar9);
      }
    }
LAB_00006c05:
    if (uVar7 != 0) {
      piVar10 = (int *)0x0;
      puVar4 = (uint *)(uVar7 + 0x24);
      uVar2 = 0;
      uVar7 = (ulonglong)*(uint *)(uVar7 + 4) - 0x24 >> 2 & 0xffffffff;
      if (uVar7 != 0) {
        do {
          if (*(int *)(ulonglong)*puVar4 == 0x54434656) {
            uVar5 = uVar2;
            piVar10 = (int *)(ulonglong)*puVar4;
            break;
          }
          uVar2 = uVar2 + 1;
          puVar4 = puVar4 + 1;
        } while (uVar2 < uVar7);
      }
    }
  }
LAB_00006c78:
  *param_1 = piVar10;
  *param_2 = uVar5;
  return;
}

