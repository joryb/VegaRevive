// rea decompile_all
// name: FUN_00007ef0
// address: 0x7ef0
// body: available
// range: 0x7ef0-0x80a7 inclusive
// non_contiguous: false
// provider: Ghidra 12.2 (ghidra)
// analysis_profile: b722ba9b533187cab24b8570d037a38800b27dcb998dd0477927ae67009e267f
// limitations: The session serves operations only after Ghidra reports default auto-analysis complete; incomplete analysis does not expose partial results.; Ghidra Program checkpoint mode is disabled: closing discards metadata edits; original executable bytes are unchanged. For stock ELF/PE/Mach-O on Linux/macOS, set REA_GHIDRA_CHECKPOINT_DIR to a private absolute directory before starting REA (restart MCP after changing its startup environment).; Cancelling an active Ghidra request terminates its ephemeral database and discards session annotations. The selected target remains open; the next provider query imports the original artifact again.; Default-space addresses use lowercase 0x-prefixed hexadecimal; other address spaces use <percent-encoded-space>:0x<hex>.; This session uses Ghidra 12.2. The bridge is verified against 12.1.4; other 12.x (>=12.1) builds are accepted and the observed version is reported.; Pseudocode is Ghidra decompiler output, not original source and not text-equivalent to Hopper output.; External functions and functions without an analyzable body return null; other decompiler failures remain explicit.
// pseudocode: provider-specific; not original source


void FUN_00007ef0(uint param_1,uint param_2)

{
  undefined4 uVar1;
  longlong lVar2;
  char cVar3;
  byte bVar4;
  undefined1 uVar5;
  int local_res8 [2];
  uint local_88 [4];
  undefined1 local_78;
  undefined8 local_77;
  undefined8 local_6f;
  undefined8 local_67;
  undefined2 local_5f;
  undefined1 local_5d;
  uint local_58;
  uint local_54 [19];
  
  local_58 = 0;
  FUN_0000e760(local_54,0,0x44);
  local_78 = 0;
  local_77 = 0;
  local_6f = 0;
  local_67 = 0;
  local_5f = 0;
  local_5d = 0;
  local_58 = local_58 ^ (local_58 ^ param_1) & 0xffffff;
  local_54[0] = local_54[0] ^ (local_54[0] ^ param_2) & 0xffffff;
  FUN_00007dac((longlong)&local_58,0);
  lVar2 = FUN_00007d44(0xb);
  local_res8[0] = 1;
  FUN_00007dac((longlong)local_res8,6);
  if (*(short *)(lVar2 + 8) == 0) {
    *(int *)(lVar2 + 4) = local_res8[0] * 0x400 + -0x20;
    *(undefined2 *)(lVar2 + 8) = 0x20;
  }
  else if (*(int *)(lVar2 + 4) == 0) {
    *(uint *)(lVar2 + 4) = local_res8[0] * 0x400 - (uint)*(ushort *)(lVar2 + 8);
  }
  lVar2 = FUN_00007d44(4);
  if ((*(byte *)(lVar2 + 2) < 3) || ((*(byte *)(lVar2 + 0x10) & 1) == 0)) {
    FUN_0000844c();
  }
  cVar3 = '\x1e';
  lVar2 = FUN_00007d44(0x1e);
  if (lVar2 != 0) {
    local_77._0_1_ = 7;
    FUN_00007dac((longlong)&local_78,cVar3 - 0x11U);
    local_77 = CONCAT71(local_77._1_7_,8);
    FUN_00007dac((longlong)&local_78,cVar3 - 0x11U);
  }
  local_88[0] = 0;
  bVar4 = 0x16;
  local_88[1] = 0;
  local_88[2] = 0;
  lVar2 = FUN_00007d78(0x16);
  if ((lVar2 != 0) && (1 < *(byte *)(lVar2 + 2))) {
    FUN_00007dac((longlong)local_88,bVar4);
    lVar2 = FUN_00007d44(4);
    if ((lVar2 != 0) && (local_88[0] != 0)) {
      *(undefined4 *)(lVar2 + 0x2c) = 0;
      *(uint *)(lVar2 + 0x28) = local_88[0] >> 8;
    }
  }
  uVar1 = FUN_000075c0(4);
  uVar5 = (undefined1)((uint)uVar1 >> 0x10);
  lVar2 = FUN_00007d44(4);
  if (2 < *(byte *)(lVar2 + 2)) {
    *(undefined1 *)(lVar2 + 0x24) = uVar5;
  }
  return;
}

