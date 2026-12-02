// rea decompile_all
// name: FUN_0000c064
// address: 0xc064
// body: available
// range: 0xc064-0xc175 inclusive
// non_contiguous: false
// provider: Ghidra 12.2 (ghidra)
// analysis_profile: b722ba9b533187cab24b8570d037a38800b27dcb998dd0477927ae67009e267f
// limitations: The session serves operations only after Ghidra reports default auto-analysis complete; incomplete analysis does not expose partial results.; Ghidra Program checkpoint mode is disabled: closing discards metadata edits; original executable bytes are unchanged. For stock ELF/PE/Mach-O on Linux/macOS, set REA_GHIDRA_CHECKPOINT_DIR to a private absolute directory before starting REA (restart MCP after changing its startup environment).; Cancelling an active Ghidra request terminates its ephemeral database and discards session annotations. The selected target remains open; the next provider query imports the original artifact again.; Default-space addresses use lowercase 0x-prefixed hexadecimal; other address spaces use <percent-encoded-space>:0x<hex>.; This session uses Ghidra 12.2. The bridge is verified against 12.1.4; other 12.x (>=12.1) builds are accepted and the observed version is reported.; Pseudocode is Ghidra decompiler output, not original source and not text-equivalent to Hopper output.; External functions and functions without an analyzable body return null; other decompiler failures remain explicit.
// pseudocode: provider-specific; not original source


undefined8 FUN_0000c064(undefined1 param_1,longlong param_2,char param_3)

{
  undefined1 uVar1;
  ulonglong uVar2;
  undefined8 uVar3;
  int *piVar4;
  byte bVar5;
  int local_28;
  undefined1 local_24;
  undefined3 uStack_23;
  uint local_20;
  undefined4 local_1c;
  int local_18;
  undefined4 local_14;
  undefined4 local_10;
  undefined4 local_c;
  
  uVar2 = FUN_00007d78(0xc);
  local_28 = 0;
  local_24 = 0;
  uStack_23 = 0;
  local_20 = 0;
  local_1c = 0;
  local_14 = 0;
  local_10 = 0;
  local_c = 0;
  if (*(byte *)(uVar2 + 3) < 7) {
LAB_0000c16e:
    return uVar2 & 0xffffffffffffff00;
  }
  if (param_3 == '\x01') {
    local_28 = (uint)*(ushort *)(param_2 + 0x300) * 100;
    uVar1 = 0x80;
    if (4 < *(byte *)(param_2 + 0x341)) {
      uVar1 = 0x88;
    }
    uStack_23 = CONCAT12(uVar1,CONCAT11(*(undefined1 *)(param_2 + 0x340),
                                        *(undefined1 *)(param_2 + 0x14)));
    local_20 = (uint)*(byte *)(param_2 + 0x2d4);
  }
  else {
    if (param_3 == '\x02') {
      local_18 = *(int *)(param_2 + 0x2d8);
      local_14 = 0x800;
      FUN_00007dac((longlong)&local_18,0x2e);
      local_14 = CONCAT13(local_14._3_1_,0x801);
      bVar5 = 0x2e;
      piVar4 = &local_18;
      goto LAB_0000c165;
    }
    if (param_3 != '\x03') goto LAB_0000c16e;
    local_28 = 0;
    local_20 = 0xff;
  }
  bVar5 = 0xc;
  piVar4 = &local_28;
  local_24 = param_1;
LAB_0000c165:
  local_18 = 0;
  uVar3 = FUN_00007dac((longlong)piVar4,bVar5);
  return CONCAT71((int7)((ulonglong)uVar3 >> 8),1);
}

