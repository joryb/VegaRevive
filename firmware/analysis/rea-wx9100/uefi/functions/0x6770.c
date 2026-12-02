// rea decompile_all
// name: FUN_00006770
// address: 0x6770
// body: available
// range: 0x6770-0x68b5 inclusive
// non_contiguous: false
// provider: Ghidra 12.2 (ghidra)
// analysis_profile: b722ba9b533187cab24b8570d037a38800b27dcb998dd0477927ae67009e267f
// limitations: The session serves operations only after Ghidra reports default auto-analysis complete; incomplete analysis does not expose partial results.; Ghidra Program checkpoint mode is disabled: closing discards metadata edits; original executable bytes are unchanged. For stock ELF/PE/Mach-O on Linux/macOS, set REA_GHIDRA_CHECKPOINT_DIR to a private absolute directory before starting REA (restart MCP after changing its startup environment).; Cancelling an active Ghidra request terminates its ephemeral database and discards session annotations. The selected target remains open; the next provider query imports the original artifact again.; Default-space addresses use lowercase 0x-prefixed hexadecimal; other address spaces use <percent-encoded-space>:0x<hex>.; This session uses Ghidra 12.2. The bridge is verified against 12.1.4; other 12.x (>=12.1) builds are accepted and the observed version is reported.; Pseudocode is Ghidra decompiler output, not original source and not text-equivalent to Hopper output.; External functions and functions without an analyzable body return null; other decompiler failures remain explicit.
// pseudocode: provider-specific; not original source


longlong FUN_00006770(longlong param_1,longlong param_2)

{
  undefined4 uVar1;
  longlong lVar2;
  longlong lVar3;
  undefined4 local_res10 [2];
  longlong local_res18 [2];
  longlong local_38;
  undefined2 local_30;
  undefined4 local_28;
  undefined2 local_24;
  undefined2 local_22;
  undefined1 local_20;
  undefined1 local_1f;
  undefined1 local_1e;
  undefined1 local_1d;
  undefined1 local_1c;
  undefined1 local_1b;
  undefined1 local_1a;
  undefined1 local_19;
  
  local_38 = 0;
  uVar1 = *(undefined4 *)(param_2 + 4);
  local_30 = 0;
  local_24 = 0xed36;
  local_22 = 0x49d0;
  lVar3 = -0x7ffffffffffffffd;
  local_28 = 0x79941ecd;
  local_20 = 0x81;
  local_1f = 0x24;
  local_1e = 0xe4;
  local_1d = 0xc3;
  local_1c = 0x1a;
  local_1b = 199;
  local_1a = 0x5c;
  local_19 = 0xd4;
  local_res18[1] = 10;
  local_res10[0] = 6;
  lVar2 = (**(code **)(DAT_0000e8d0 + 0x48))
                    (L"AmdAcpiVar",&local_28,local_res10,local_res18 + 1,&local_38);
  local_res18[0] = 0;
  if (lVar2 == 0) {
    local_res18[0] = local_38;
  }
  if (local_res18[0] == 0) {
    local_res18[0] = param_1;
  }
  if (DAT_0000e898 != (undefined8 *)0x0) {
    (*(code *)DAT_0000e898[1])(DAT_0000e898);
    lVar3 = (*(code *)*DAT_0000e898)(DAT_0000e898,param_2,uVar1,local_res18);
    if (lVar3 == 0) goto LAB_00006897;
  }
  if (DAT_0000e8a0 != 0) {
    lVar3 = (**(code **)(DAT_0000e8a0 + 8))(DAT_0000e8a0,param_2,1,6,local_res18);
  }
  if (lVar3 != 0) {
    return lVar3;
  }
LAB_00006897:
  FUN_00006c9c(local_res18[0],'\0');
  return 0;
}

