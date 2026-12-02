// rea decompile_all
// name: FUN_00004f6c
// address: 0x4f6c
// body: available
// range: 0x4f6c-0x5045 inclusive
// non_contiguous: false
// provider: Ghidra 12.2 (ghidra)
// analysis_profile: b722ba9b533187cab24b8570d037a38800b27dcb998dd0477927ae67009e267f
// limitations: The session serves operations only after Ghidra reports default auto-analysis complete; incomplete analysis does not expose partial results.; Ghidra Program checkpoint mode is disabled: closing discards metadata edits; original executable bytes are unchanged. For stock ELF/PE/Mach-O on Linux/macOS, set REA_GHIDRA_CHECKPOINT_DIR to a private absolute directory before starting REA (restart MCP after changing its startup environment).; Cancelling an active Ghidra request terminates its ephemeral database and discards session annotations. The selected target remains open; the next provider query imports the original artifact again.; Default-space addresses use lowercase 0x-prefixed hexadecimal; other address spaces use <percent-encoded-space>:0x<hex>.; This session uses Ghidra 12.2. The bridge is verified against 12.1.4; other 12.x (>=12.1) builds are accepted and the observed version is reported.; Pseudocode is Ghidra decompiler output, not original source and not text-equivalent to Hopper output.; External functions and functions without an analyzable body return null; other decompiler failures remain explicit.
// pseudocode: provider-specific; not original source


void FUN_00004f6c(longlong param_1,longlong param_2,uint param_3,undefined8 param_4,uint param_5,
                 char param_6)

{
  uint uVar1;
  undefined8 uVar2;
  longlong lVar3;
  
  if (param_6 == '\0') {
    if (((param_5 & 7) == 0) && ((param_3 & 7) == 0)) {
      lVar3 = *(longlong *)(param_1 + 0x20);
      if (lVar3 == 0) {
        return;
      }
      if (param_2 == 0) {
        return;
      }
      uVar1 = param_5 >> 3;
      uVar2 = 3;
    }
    else {
      lVar3 = *(longlong *)(param_1 + 0x20);
      if (lVar3 == 0) {
        return;
      }
      if (param_2 == 0) {
        return;
      }
      uVar1 = param_5 >> 2;
      uVar2 = 2;
    }
    (**(code **)(lVar3 + 0x18))(lVar3,uVar2,*(undefined1 *)(param_1 + 0xde),param_3,uVar1,param_2);
  }
  else {
    if (((param_5 & 7) == 0) && ((param_3 & 7) == 0)) {
      lVar3 = *(longlong *)(param_1 + 0x20);
      if (lVar3 == 0) {
        return;
      }
      if (param_2 == 0) {
        return;
      }
      uVar1 = param_5 >> 3;
      uVar2 = 3;
    }
    else {
      lVar3 = *(longlong *)(param_1 + 0x20);
      if (lVar3 == 0) {
        return;
      }
      if (param_2 == 0) {
        return;
      }
      uVar1 = param_5 >> 2;
      uVar2 = 2;
    }
    (**(code **)(lVar3 + 0x10))(lVar3,uVar2,*(undefined1 *)(param_1 + 0xde),param_3,uVar1,param_2);
  }
  return;
}

