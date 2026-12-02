// rea decompile_all
// name: FUN_0000647c
// address: 0x647c
// body: available
// range: 0x647c-0x6641 inclusive
// non_contiguous: false
// provider: Ghidra 12.2 (ghidra)
// analysis_profile: b722ba9b533187cab24b8570d037a38800b27dcb998dd0477927ae67009e267f
// limitations: The session serves operations only after Ghidra reports default auto-analysis complete; incomplete analysis does not expose partial results.; Ghidra Program checkpoint mode is disabled: closing discards metadata edits; original executable bytes are unchanged. For stock ELF/PE/Mach-O on Linux/macOS, set REA_GHIDRA_CHECKPOINT_DIR to a private absolute directory before starting REA (restart MCP after changing its startup environment).; Cancelling an active Ghidra request terminates its ephemeral database and discards session annotations. The selected target remains open; the next provider query imports the original artifact again.; Default-space addresses use lowercase 0x-prefixed hexadecimal; other address spaces use <percent-encoded-space>:0x<hex>.; This session uses Ghidra 12.2. The bridge is verified against 12.1.4; other 12.x (>=12.1) builds are accepted and the observed version is reported.; Pseudocode is Ghidra decompiler output, not original source and not text-equivalent to Hopper output.; External functions and functions without an analyzable body return null; other decompiler failures remain explicit.
// pseudocode: provider-specific; not original source


longlong FUN_0000647c(longlong param_1)

{
  uint uVar1;
  longlong lVar2;
  char cVar3;
  undefined4 *puVar4;
  longlong lVar5;
  ulonglong uVar6;
  longlong lVar7;
  undefined8 local_res10;
  longlong local_res18;
  ulonglong local_res20;
  
  lVar5 = 0;
  local_res10 = 0;
  local_res18 = 0;
  local_res20 = 0;
  lVar7 = -0x7ffffffffffffffd;
  puVar4 = FUN_000068b8(param_1);
  if (puVar4 == (undefined4 *)0x0) {
    return -0x7ffffffffffffffd;
  }
  if (((DAT_0000e898 == (undefined8 *)0x0) ||
      (lVar7 = (*(code *)*DAT_0000e898)(DAT_0000e898,puVar4,puVar4[1],&local_res10), lVar7 != 0)) &&
     (DAT_0000e8a0 != 0)) {
    lVar7 = (**(code **)(DAT_0000e8a0 + 8))(DAT_0000e8a0,puVar4,1,6,&local_res10);
  }
  if (((lVar7 < 0) || (FUN_00006c9c(local_res10,'\x01'), DAT_0000e8a8 != 0)) || (DAT_0000e8b0 != 0))
  goto LAB_0000660f;
  FUN_00006abc(&local_res18,&local_res20);
  lVar2 = local_res18;
  if (local_res18 != 0) {
    if ((DAT_0000e8a8 == 0) && (DAT_0000e8b0 == 0)) goto LAB_0000660f;
    uVar1 = *(uint *)(local_res18 + 4);
    lVar5 = FUN_0000e2ec(4,(ulonglong)uVar1);
    if (lVar5 != 0) {
      (**(code **)(DAT_0000e8c8 + 0x160))(lVar5,lVar2,(ulonglong)uVar1);
      if (DAT_0000e8a8 != 0) {
        (**(code **)(DAT_0000e8c8 + 0x160))(lVar5 + 10,DAT_0000e8a8,6);
      }
      if (DAT_0000e8b0 != 0) {
        (**(code **)(DAT_0000e8c8 + 0x160))(lVar5 + 0x10,DAT_0000e8b0,8);
      }
      uVar6 = 0;
      cVar3 = '\0';
      if (*(int *)(lVar5 + 4) != 0) {
        do {
          cVar3 = cVar3 + *(char *)(uVar6 + lVar2);
          uVar6 = uVar6 + 1;
        } while (uVar6 < *(uint *)(lVar5 + 4));
      }
      *(char *)(lVar5 + 9) = -cVar3;
      FUN_00006770(local_res20,lVar5);
      goto LAB_0000660f;
    }
  }
  lVar7 = -0x7ffffffffffffffd;
LAB_0000660f:
  (**(code **)(DAT_0000e8c8 + 0x48))(puVar4);
  if (lVar5 != 0) {
    (**(code **)(DAT_0000e8c8 + 0x48))(lVar5);
  }
  return lVar7;
}

