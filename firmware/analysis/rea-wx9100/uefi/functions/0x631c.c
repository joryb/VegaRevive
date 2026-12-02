// rea decompile_all
// name: FUN_0000631c
// address: 0x631c
// body: available
// range: 0x631c-0x6479 inclusive
// non_contiguous: false
// provider: Ghidra 12.2 (ghidra)
// analysis_profile: b722ba9b533187cab24b8570d037a38800b27dcb998dd0477927ae67009e267f
// limitations: The session serves operations only after Ghidra reports default auto-analysis complete; incomplete analysis does not expose partial results.; Ghidra Program checkpoint mode is disabled: closing discards metadata edits; original executable bytes are unchanged. For stock ELF/PE/Mach-O on Linux/macOS, set REA_GHIDRA_CHECKPOINT_DIR to a private absolute directory before starting REA (restart MCP after changing its startup environment).; Cancelling an active Ghidra request terminates its ephemeral database and discards session annotations. The selected target remains open; the next provider query imports the original artifact again.; Default-space addresses use lowercase 0x-prefixed hexadecimal; other address spaces use <percent-encoded-space>:0x<hex>.; This session uses Ghidra 12.2. The bridge is verified against 12.1.4; other 12.x (>=12.1) builds are accepted and the observed version is reported.; Pseudocode is Ghidra decompiler output, not original source and not text-equivalent to Hopper output.; External functions and functions without an analyzable body return null; other decompiler failures remain explicit.
// pseudocode: provider-specific; not original source


undefined1 FUN_0000631c(longlong param_1,longlong *param_2,undefined8 *param_3)

{
  undefined1 uVar1;
  longlong lVar2;
  int *piVar3;
  uint uVar4;
  ulonglong uVar5;
  char cVar6;
  undefined1 local_res8 [8];
  int *local_res10 [2];
  ulonglong local_res20;
  int local_48 [2];
  int local_40 [2];
  int local_38 [2];
  undefined1 local_30 [8];
  
  uVar1 = 0;
  *param_2 = 0;
  local_res20 = 0;
  cVar6 = '\0';
  lVar2 = (**(code **)(param_1 + 0x70))(param_1,local_30,local_38,local_40,local_48);
  if (lVar2 < 0) {
    uVar1 = 0;
  }
  else {
    FUN_00006abc(local_res10,&local_res20);
    if (local_res10[0] == (int *)0x0) {
      if (DAT_0000e8a0 != (undefined8 *)0x0) {
        do {
          lVar2 = (*(code *)*DAT_0000e8a0)(DAT_0000e8a0,cVar6,local_res10,local_res8,&local_res20);
          if (-1 < lVar2) {
            if (((*local_res10[0] == 0x54434656) &&
                (*(longlong *)(local_res10[0] + 9) == 0x49cfc6bd5da39b32)) &&
               (*(longlong *)(local_res10[0] + 0xb) == -0x588632d11b17596b)) goto LAB_00006417;
            (**(code **)(DAT_0000e8c8 + 0x48))();
          }
          cVar6 = cVar6 + '\x01';
        } while (-1 < lVar2);
      }
    }
    else {
LAB_00006417:
      *param_2 = (longlong)local_res10[0];
      *param_3 = local_res20;
    }
    if (*param_2 != 0) {
      uVar5 = 0x4c;
      while (((piVar3 = (int *)(uVar5 + (longlong)local_res10[0]), *piVar3 != local_38[0] ||
              (piVar3[1] != local_40[0])) || (piVar3[2] != local_48[0]))) {
        uVar4 = (int)uVar5 + 0x1c + piVar3[6];
        uVar5 = (ulonglong)uVar4;
        if ((piVar3[6] == 0) || (*(uint *)(*param_2 + 4) < uVar4)) goto LAB_0000646f;
      }
      uVar1 = 1;
    }
  }
LAB_0000646f:
  return uVar1;
}

