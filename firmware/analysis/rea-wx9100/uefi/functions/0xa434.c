// rea decompile_all
// name: FUN_0000a434
// address: 0xa434
// body: available
// range: 0xa434-0xa61d inclusive
// non_contiguous: false
// provider: Ghidra 12.2 (ghidra)
// analysis_profile: b722ba9b533187cab24b8570d037a38800b27dcb998dd0477927ae67009e267f
// limitations: The session serves operations only after Ghidra reports default auto-analysis complete; incomplete analysis does not expose partial results.; Ghidra Program checkpoint mode is disabled: closing discards metadata edits; original executable bytes are unchanged. For stock ELF/PE/Mach-O on Linux/macOS, set REA_GHIDRA_CHECKPOINT_DIR to a private absolute directory before starting REA (restart MCP after changing its startup environment).; Cancelling an active Ghidra request terminates its ephemeral database and discards session annotations. The selected target remains open; the next provider query imports the original artifact again.; Default-space addresses use lowercase 0x-prefixed hexadecimal; other address spaces use <percent-encoded-space>:0x<hex>.; This session uses Ghidra 12.2. The bridge is verified against 12.1.4; other 12.x (>=12.1) builds are accepted and the observed version is reported.; Pseudocode is Ghidra decompiler output, not original source and not text-equivalent to Hopper output.; External functions and functions without an analyzable body return null; other decompiler failures remain explicit.
// pseudocode: provider-specific; not original source


void FUN_0000a434(undefined2 *param_1,char param_2,longlong param_3)

{
  char local_res8 [9];
  ushort local_res11;
  undefined1 local_res13;
  short local_38;
  undefined8 local_36;
  undefined8 local_2e;
  undefined4 local_26;
  undefined2 local_22;
  
  if (param_2 == '\0') {
    FUN_0000c064(8,param_3,'\x02');
  }
  if (param_3 != 0) {
    local_res13 = 0;
    local_res8[8] = *(undefined1 *)(param_3 + 0x2d4);
    local_res11 = 1;
    FUN_00007dac((longlong)(local_res8 + 8),0x27);
    local_res8[8] = *(undefined1 *)(param_3 + 0x2d4);
    local_res13 = 0;
    local_res11 = 1;
    FUN_00007dac((longlong)(local_res8 + 8),0x2c);
    FUN_00009440(0,param_2,(undefined2 *)0x0);
    FUN_0000c064(*(undefined1 *)(param_3 + 0x34c),param_3,'\x01');
    local_38 = 0;
    local_36 = 0;
    local_2e = 0;
    local_26 = 0;
    local_22 = 0;
    if (*(short *)(param_3 + 0x302) != 0) {
      local_36 = *(undefined8 *)(param_3 + 0x304);
      local_2e = CONCAT26(*(undefined2 *)(param_3 + 0x318),*(undefined6 *)(param_3 + 0x30c));
      local_26 = (uint)CONCAT12(*(undefined1 *)(param_3 + 0x2d4),*(undefined2 *)(param_3 + 0x316));
      local_38 = *(short *)(param_3 + 0x302);
      FUN_00007dac((longlong)&local_38,0x31);
    }
    local_res13 = 0;
    local_res8[8] = *(undefined1 *)(param_3 + 0x2d4);
    local_res11 = (ushort)*(byte *)(param_3 + 0x2d0);
    FUN_00007dac((longlong)(local_res8 + 8),0x21);
  }
  FUN_00009440(1,param_2,param_1);
  if ((*(byte *)((longlong)param_1 + 9) & 0x40) == 0) {
    local_res8[1] = 1;
    local_res8[6] = 0;
    local_res8[7] = 0;
    local_res8[2] = '\0';
    local_res8[3] = '\0';
    local_res8[4] = 0;
    local_res8[5] = 1;
    local_res8[0] = param_2;
    FUN_00007dac((longlong)local_res8,0x2d);
  }
  return;
}

