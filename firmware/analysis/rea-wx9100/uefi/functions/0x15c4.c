// rea decompile_all
// name: FUN_000015c4
// address: 0x15c4
// body: available
// range: 0x15c4-0x1824 inclusive
// non_contiguous: false
// provider: Ghidra 12.2 (ghidra)
// analysis_profile: b722ba9b533187cab24b8570d037a38800b27dcb998dd0477927ae67009e267f
// limitations: The session serves operations only after Ghidra reports default auto-analysis complete; incomplete analysis does not expose partial results.; Ghidra Program checkpoint mode is disabled: closing discards metadata edits; original executable bytes are unchanged. For stock ELF/PE/Mach-O on Linux/macOS, set REA_GHIDRA_CHECKPOINT_DIR to a private absolute directory before starting REA (restart MCP after changing its startup environment).; Cancelling an active Ghidra request terminates its ephemeral database and discards session annotations. The selected target remains open; the next provider query imports the original artifact again.; Default-space addresses use lowercase 0x-prefixed hexadecimal; other address spaces use <percent-encoded-space>:0x<hex>.; This session uses Ghidra 12.2. The bridge is verified against 12.1.4; other 12.x (>=12.1) builds are accepted and the observed version is reported.; Pseudocode is Ghidra decompiler output, not original source and not text-equivalent to Hopper output.; External functions and functions without an analyzable body return null; other decompiler failures remain explicit.
// pseudocode: provider-specific; not original source


/* WARNING: Removing unreachable block (ram,0x000017a8) */

longlong FUN_000015c4(longlong param_1,longlong param_2,uint *param_3)

{
  short *psVar1;
  bool bVar2;
  longlong lVar3;
  longlong lVar4;
  undefined8 uVar5;
  longlong lVar6;
  uint *local_res18;
  uint local_res20 [2];
  longlong local_68 [2];
  short local_58;
  ushort local_56;
  
  if ((DAT_0000e7f0 == 0) || (param_2 == DAT_0000e7f0)) {
    local_res18 = param_3;
    if (DAT_0000e7f8 == 0) {
      lVar3 = (**(code **)(DAT_0000e8c8 + 0x118))
                        (param_2,0xc58,local_68,*(undefined8 *)(param_1 + 0x28),param_2,0x10);
      if (lVar3 < 0) {
        return lVar3;
      }
      lVar3 = (**(code **)(local_68[0] + 0x30))(local_68[0],2,0,0x10,&local_58);
      if ((((-1 < lVar3) && (lVar3 = -0x7ffffffffffffffd, *(longlong *)(local_68[0] + 0x98) != 0))
          && (psVar1 = *(short **)(local_68[0] + 0x98), *(int *)(psVar1 + 2) != 0xef1)) &&
         ((*psVar1 == -0x55ab &&
          (*(int *)((ulonglong)(ushort)psVar1[0xc] + (longlong)psVar1) == 0x52494350)))) {
        lVar6 = 0;
        lVar4 = (ulonglong)*(ushort *)((ulonglong)(ushort)psVar1[0x24] + 0x20 + (longlong)psVar1) +
                4 + (longlong)psVar1;
        if ((lVar4 != 0) && (*(short *)(lVar4 + 0x2c) != 0)) {
          lVar6 = (ulonglong)*(ushort *)(lVar4 + 0x2c) + (longlong)psVar1;
        }
        bVar2 = false;
        if (3 < *(byte *)(lVar6 + 3)) {
          bVar2 = false;
          if (*(short *)(lVar6 + 4) == 0) {
            bVar2 = true;
          }
        }
        if (((*(int *)((ulonglong)
                       *(ushort *)((ulonglong)(ushort)psVar1[0x24] + 0xe + (longlong)psVar1) +
                      (longlong)psVar1) == -0x21524111) && (!bVar2)) ||
           ((uVar5 = FUN_000051a0(local_56,local_58,
                                  *(ushort *)((ulonglong)(ushort)psVar1[0xc] + 6 + (longlong)psVar1)
                                 ), (char)uVar5 != '\0' && (!bVar2)))) {
          lVar3 = FUN_00003284(&local_res18);
        }
      }
      (**(code **)(DAT_0000e8c8 + 0x120))(param_2,0xc58,*(undefined8 *)(param_1 + 0x28),param_2);
      if (lVar3 == 0) {
        DAT_0000e7f0 = param_2;
      }
    }
    else {
      if (*(longlong *)(DAT_0000e7e8 + 8) == param_2) {
        lVar3 = DAT_0000e7e8;
        lVar4 = FUN_00003284(&local_res18);
        if ((lVar4 != -0x7ffffffffffffffe) &&
           (uVar5 = FUN_00003114(lVar3,local_res18,local_res20), (char)uVar5 != '\0')) {
          lVar3 = 0;
          goto LAB_0000180d;
        }
      }
      lVar3 = -0x7ffffffffffffffd;
    }
  }
  else {
    lVar3 = -0x7ffffffffffffffd;
  }
LAB_0000180d:
  return lVar3;
}

