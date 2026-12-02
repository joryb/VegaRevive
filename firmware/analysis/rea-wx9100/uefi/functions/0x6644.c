// rea decompile_all
// name: FUN_00006644
// address: 0x6644
// body: available
// range: 0x6644-0x676e inclusive
// non_contiguous: false
// provider: Ghidra 12.2 (ghidra)
// analysis_profile: b722ba9b533187cab24b8570d037a38800b27dcb998dd0477927ae67009e267f
// limitations: The session serves operations only after Ghidra reports default auto-analysis complete; incomplete analysis does not expose partial results.; Ghidra Program checkpoint mode is disabled: closing discards metadata edits; original executable bytes are unchanged. For stock ELF/PE/Mach-O on Linux/macOS, set REA_GHIDRA_CHECKPOINT_DIR to a private absolute directory before starting REA (restart MCP after changing its startup environment).; Cancelling an active Ghidra request terminates its ephemeral database and discards session annotations. The selected target remains open; the next provider query imports the original artifact again.; Default-space addresses use lowercase 0x-prefixed hexadecimal; other address spaces use <percent-encoded-space>:0x<hex>.; This session uses Ghidra 12.2. The bridge is verified against 12.1.4; other 12.x (>=12.1) builds are accepted and the observed version is reported.; Pseudocode is Ghidra decompiler output, not original source and not text-equivalent to Hopper output.; External functions and functions without an analyzable body return null; other decompiler failures remain explicit.
// pseudocode: provider-specific; not original source


longlong FUN_00006644(longlong param_1,longlong param_2,longlong *param_3)

{
  int iVar1;
  int iVar2;
  int iVar3;
  longlong lVar4;
  undefined4 *puVar5;
  ulonglong uVar6;
  longlong lVar7;
  char cVar8;
  longlong local_38 [2];
  
  lVar7 = -0x7ffffffffffffffd;
  puVar5 = FUN_000068b8(param_1);
  cVar8 = '\0';
  if (puVar5 != (undefined4 *)0x0) {
    iVar2 = puVar5[0x19];
    lVar4 = *param_3;
    iVar3 = *(int *)(lVar4 + 4);
    iVar1 = iVar2 + 0x1c + iVar3;
    lVar7 = (**(code **)(DAT_0000e8c8 + 0x40))(4,iVar1,local_38);
    if (lVar7 == 0) {
      uVar6 = (ulonglong)(iVar3 - 0x1c);
      (**(code **)(DAT_0000e8c8 + 0x160))(local_38[0],lVar4,uVar6);
      (**(code **)(DAT_0000e8c8 + 0x160))(local_38[0] + uVar6,puVar5 + 0x13,iVar2 + 0x38);
      *(int *)(local_38[0] + 4) = iVar1;
      uVar6 = 0;
      if (*(int *)(local_38[0] + 4) != 0) {
        do {
          cVar8 = cVar8 + *(char *)(uVar6 + local_38[0]);
          uVar6 = uVar6 + 1;
        } while (uVar6 < *(uint *)(local_38[0] + 4));
      }
      *(char *)(local_38[0] + 9) = -cVar8;
      FUN_00006770(param_2,local_38[0]);
      (**(code **)(DAT_0000e8c8 + 0x48))(local_38[0]);
    }
    (**(code **)(DAT_0000e8c8 + 0x48))(puVar5);
  }
  return lVar7;
}

