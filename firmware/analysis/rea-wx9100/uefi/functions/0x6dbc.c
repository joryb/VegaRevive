// rea decompile_all
// name: FUN_00006dbc
// address: 0x6dbc
// body: available
// range: 0x6dbc-0x6efe inclusive
// non_contiguous: false
// provider: Ghidra 12.2 (ghidra)
// analysis_profile: b722ba9b533187cab24b8570d037a38800b27dcb998dd0477927ae67009e267f
// limitations: The session serves operations only after Ghidra reports default auto-analysis complete; incomplete analysis does not expose partial results.; Ghidra Program checkpoint mode is disabled: closing discards metadata edits; original executable bytes are unchanged. For stock ELF/PE/Mach-O on Linux/macOS, set REA_GHIDRA_CHECKPOINT_DIR to a private absolute directory before starting REA (restart MCP after changing its startup environment).; Cancelling an active Ghidra request terminates its ephemeral database and discards session annotations. The selected target remains open; the next provider query imports the original artifact again.; Default-space addresses use lowercase 0x-prefixed hexadecimal; other address spaces use <percent-encoded-space>:0x<hex>.; This session uses Ghidra 12.2. The bridge is verified against 12.1.4; other 12.x (>=12.1) builds are accepted and the observed version is reported.; Pseudocode is Ghidra decompiler output, not original source and not text-equivalent to Hopper output.; External functions and functions without an analyzable body return null; other decompiler failures remain explicit.
// pseudocode: provider-specific; not original source


undefined8 FUN_00006dbc(longlong param_1,uint param_2,undefined8 param_3)

{
  undefined8 uVar1;
  undefined1 uVar2;
  undefined7 uVar3;
  uint uVar4;
  longlong lVar5;
  undefined1 local_res8 [8];
  uint local_res10 [2];
  
  uVar3 = (undefined7)((ulonglong)param_3 >> 8);
  local_res10[0] = param_2 << 2;
  if (local_res10[0] < *(uint *)(param_1 + 0x68)) {
    lVar5 = *(longlong *)(param_1 + 0x20);
    if (lVar5 == 0) {
      return 0x8000000000000002;
    }
    uVar2 = *(undefined1 *)(param_1 + 0xdc);
    uVar4 = local_res10[0];
  }
  else {
    if ((param_2 & 0x3fffffff) >> 0x1d == 0) {
      FUN_00006d84(*(longlong *)(param_1 + 0x20),2,CONCAT71(uVar3,*(undefined1 *)(param_1 + 0xdc)),
                   0x30,local_res10);
      lVar5 = *(longlong *)(param_1 + 0x20);
      if (lVar5 != 0) {
        (**(code **)(lVar5 + 0x10))(lVar5,2,*(undefined1 *)(param_1 + 0xdc),0x30,1,local_res8);
      }
      lVar5 = *(longlong *)(param_1 + 0x20);
      if (lVar5 == 0) {
        return 0x8000000000000002;
      }
      uVar4 = 0x34;
    }
    else {
      FUN_00006d84(*(longlong *)(param_1 + 0x20),2,CONCAT71(uVar3,*(undefined1 *)(param_1 + 0xdc)),0
                   ,local_res10);
      lVar5 = *(longlong *)(param_1 + 0x20);
      if (lVar5 != 0) {
        (**(code **)(lVar5 + 0x10))(lVar5,2,*(undefined1 *)(param_1 + 0xdc),0,1,local_res8);
      }
      lVar5 = *(longlong *)(param_1 + 0x20);
      if (lVar5 == 0) {
        return 0x8000000000000002;
      }
      uVar4 = 4;
    }
    uVar2 = *(undefined1 *)(param_1 + 0xdc);
  }
  uVar1 = (**(code **)(lVar5 + 0x10))(lVar5,2,uVar2,uVar4,1,param_3);
  return uVar1;
}

