// rea decompile_all
// name: FUN_0000bbe8
// address: 0xbbe8
// body: available
// range: 0xbbe8-0xbd0f inclusive
// non_contiguous: false
// provider: Ghidra 12.2 (ghidra)
// analysis_profile: b722ba9b533187cab24b8570d037a38800b27dcb998dd0477927ae67009e267f
// limitations: The session serves operations only after Ghidra reports default auto-analysis complete; incomplete analysis does not expose partial results.; Ghidra Program checkpoint mode is disabled: closing discards metadata edits; original executable bytes are unchanged. For stock ELF/PE/Mach-O on Linux/macOS, set REA_GHIDRA_CHECKPOINT_DIR to a private absolute directory before starting REA (restart MCP after changing its startup environment).; Cancelling an active Ghidra request terminates its ephemeral database and discards session annotations. The selected target remains open; the next provider query imports the original artifact again.; Default-space addresses use lowercase 0x-prefixed hexadecimal; other address spaces use <percent-encoded-space>:0x<hex>.; This session uses Ghidra 12.2. The bridge is verified against 12.1.4; other 12.x (>=12.1) builds are accepted and the observed version is reported.; Pseudocode is Ghidra decompiler output, not original source and not text-equivalent to Hopper output.; External functions and functions without an analyzable body return null; other decompiler failures remain explicit.
// pseudocode: provider-specific; not original source


undefined1
FUN_0000bbe8(undefined1 param_1,char param_2,uint param_3,longlong param_4,short param_5,
            undefined1 *param_6,ushort param_7)

{
  uint uVar1;
  byte bVar2;
  byte bVar3;
  undefined2 local_res20;
  undefined4 local_res22;
  short local_res26;
  
  local_res22 = 0;
  local_res26 = 0;
  local_res20 = 0;
  bVar3 = ((byte)(param_3 >> 0x18) & 0xf) + 1;
  FUN_0000a3ec(0x1f00,param_3);
  if ((param_5 == 0) && (bVar3 != 0)) {
    bVar2 = 0;
    uVar1 = (int)(bVar3 + 3) >> 2;
    if (uVar1 != 0) {
      do {
        FUN_0000a3ec(0x1f04,*(uint *)(param_4 + (ulonglong)bVar2 * 4));
        bVar2 = bVar2 + 1;
      } while (bVar2 < uVar1);
    }
  }
  bVar3 = 0;
  do {
    local_res20 = 0x1f00;
    local_res22 = (uint)CONCAT12(param_1,param_5);
    local_res26 = (ushort)(byte)(param_2 - 1) << 8;
    FUN_00007dac((longlong)&local_res20,0x4e);
    if ((local_res22._3_1_ == ' ') || (local_res22._3_1_ == -0x80)) {
      uVar1 = (uint)param_7;
    }
    else {
      if (local_res22._3_1_ == '\0') {
        *param_6 = (undefined1)local_res26;
        return 0;
      }
      uVar1 = 400;
    }
    FUN_00008174(uVar1);
    bVar3 = bVar3 + 1;
  } while (bVar3 < 6);
  return local_res22._3_1_;
}

