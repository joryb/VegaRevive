// rea decompile_all
// name: FUN_00006f00
// address: 0x6f00
// body: available
// range: 0x6f00-0x7066 inclusive
// non_contiguous: false
// provider: Ghidra 12.2 (ghidra)
// analysis_profile: b722ba9b533187cab24b8570d037a38800b27dcb998dd0477927ae67009e267f
// limitations: The session serves operations only after Ghidra reports default auto-analysis complete; incomplete analysis does not expose partial results.; Ghidra Program checkpoint mode is disabled: closing discards metadata edits; original executable bytes are unchanged. For stock ELF/PE/Mach-O on Linux/macOS, set REA_GHIDRA_CHECKPOINT_DIR to a private absolute directory before starting REA (restart MCP after changing its startup environment).; Cancelling an active Ghidra request terminates its ephemeral database and discards session annotations. The selected target remains open; the next provider query imports the original artifact again.; Default-space addresses use lowercase 0x-prefixed hexadecimal; other address spaces use <percent-encoded-space>:0x<hex>.; This session uses Ghidra 12.2. The bridge is verified against 12.1.4; other 12.x (>=12.1) builds are accepted and the observed version is reported.; Pseudocode is Ghidra decompiler output, not original source and not text-equivalent to Hopper output.; External functions and functions without an analyzable body return null; other decompiler failures remain explicit.
// pseudocode: provider-specific; not original source


undefined8 FUN_00006f00(longlong param_1,uint param_2,undefined8 param_3)

{
  undefined8 uVar1;
  longlong lVar2;
  undefined4 uVar3;
  undefined4 uVar4;
  undefined8 uVar5;
  undefined1 local_res8 [8];
  uint local_res10 [2];
  undefined4 local_res18 [4];
  
  local_res18[0] = (undefined4)param_3;
  uVar4 = (undefined4)((ulonglong)param_3 >> 0x20);
  uVar3 = CONCAT31((int3)((ulonglong)param_3 >> 8),*(undefined1 *)(param_1 + 0xdc));
  local_res10[0] = param_2 << 2;
  lVar2 = *(longlong *)(param_1 + 0x20);
  if (local_res10[0] < *(uint *)(param_1 + 0x68)) {
    uVar1 = FUN_00006d84(lVar2,2,CONCAT44(uVar4,uVar3),(ulonglong)local_res10[0],local_res18);
  }
  else {
    if ((param_2 & 0x3fffffff) >> 0x1d == 0) {
      FUN_00006d84(lVar2,2,CONCAT44(uVar4,uVar3),0x30,local_res10);
      lVar2 = *(longlong *)(param_1 + 0x20);
      if (lVar2 != 0) {
        uVar3 = CONCAT31((int3)((uint)uVar3 >> 8),*(undefined1 *)(param_1 + 0xdc));
        (**(code **)(lVar2 + 0x10))(lVar2,2,uVar3,0x30,1,local_res8);
      }
      uVar1 = FUN_00006d84(*(longlong *)(param_1 + 0x20),2,
                           CONCAT44(uVar4,CONCAT31((int3)((uint)uVar3 >> 8),
                                                   *(undefined1 *)(param_1 + 0xdc))),0x34,
                           local_res18);
      lVar2 = *(longlong *)(param_1 + 0x20);
      if (lVar2 == 0) {
        return uVar1;
      }
      uVar5 = 0x30;
    }
    else {
      FUN_00006d84(lVar2,2,CONCAT44(uVar4,uVar3),0,local_res10);
      lVar2 = *(longlong *)(param_1 + 0x20);
      if (lVar2 != 0) {
        uVar3 = CONCAT31((int3)((uint)uVar3 >> 8),*(undefined1 *)(param_1 + 0xdc));
        (**(code **)(lVar2 + 0x10))(lVar2,2,uVar3,0,1,local_res8);
      }
      uVar1 = FUN_00006d84(*(longlong *)(param_1 + 0x20),2,
                           CONCAT44(uVar4,CONCAT31((int3)((uint)uVar3 >> 8),
                                                   *(undefined1 *)(param_1 + 0xdc))),4,local_res18);
      lVar2 = *(longlong *)(param_1 + 0x20);
      if (lVar2 == 0) {
        return uVar1;
      }
      uVar5 = 0;
    }
    (**(code **)(lVar2 + 0x10))(lVar2,2,*(undefined1 *)(param_1 + 0xdc),uVar5,1,local_res8);
  }
  return uVar1;
}

