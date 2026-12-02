// rea decompile_all
// name: FUN_000087d0
// address: 0x87d0
// body: available
// range: 0x87d0-0x88ae inclusive
// non_contiguous: false
// provider: Ghidra 12.2 (ghidra)
// analysis_profile: b722ba9b533187cab24b8570d037a38800b27dcb998dd0477927ae67009e267f
// limitations: The session serves operations only after Ghidra reports default auto-analysis complete; incomplete analysis does not expose partial results.; Ghidra Program checkpoint mode is disabled: closing discards metadata edits; original executable bytes are unchanged. For stock ELF/PE/Mach-O on Linux/macOS, set REA_GHIDRA_CHECKPOINT_DIR to a private absolute directory before starting REA (restart MCP after changing its startup environment).; Cancelling an active Ghidra request terminates its ephemeral database and discards session annotations. The selected target remains open; the next provider query imports the original artifact again.; Default-space addresses use lowercase 0x-prefixed hexadecimal; other address spaces use <percent-encoded-space>:0x<hex>.; This session uses Ghidra 12.2. The bridge is verified against 12.1.4; other 12.x (>=12.1) builds are accepted and the observed version is reported.; Pseudocode is Ghidra decompiler output, not original source and not text-equivalent to Hopper output.; External functions and functions without an analyzable body return null; other decompiler failures remain explicit.
// pseudocode: provider-specific; not original source


longlong FUN_000087d0(longlong param_1,uint param_2,undefined8 *param_3,undefined8 *param_4)

{
  longlong lVar1;
  undefined8 uVar2;
  ushort local_28 [16];
  
  local_28[0] = 0;
  local_28[1] = 0;
  local_28[2] = 0;
  local_28[3] = 0;
  local_28[4] = 0;
  local_28[5] = 0;
  local_28[6] = 0;
  local_28[7] = 0;
  local_28[8] = 0;
  local_28[9] = 0;
  local_28[10] = 0;
  local_28[0xb] = 0;
  local_28[0xc] = 0;
  local_28[0xd] = 0;
  local_28[0xe] = 0;
  local_28[0xf] = 0;
  if (*(char *)(param_1 + 0xe4) == '\0') {
    lVar1 = -0x7fffffffffffffed;
  }
  else if (((param_4 == (undefined8 *)0x0) || (param_3 == (undefined8 *)0x0)) ||
          (**(uint **)(param_1 + 0x18) <= param_2)) {
    lVar1 = -0x7ffffffffffffffe;
  }
  else {
    uVar2 = 0;
    lVar1 = (**(code **)(DAT_0000e8c8 + 0x40))(4,0x24,param_4);
    if (-1 < lVar1) {
      *param_3 = 0x24;
      FUN_00009d30(*(ushort *)(*(longlong *)(param_1 + 0x68) + (ulonglong)param_2 * 2),
                   CONCAT71((int7)((ulonglong)uVar2 >> 8),2),local_28);
      FUN_00009324((undefined4 *)*param_4,param_1 + -0x28,(ulonglong)param_2,local_28);
      lVar1 = 0;
    }
  }
  return lVar1;
}

