// rea decompile_all
// name: FUN_00003308
// address: 0x3308
// body: available
// range: 0x3308-0x3436 inclusive
// non_contiguous: false
// provider: Ghidra 12.2 (ghidra)
// analysis_profile: b722ba9b533187cab24b8570d037a38800b27dcb998dd0477927ae67009e267f
// limitations: The session serves operations only after Ghidra reports default auto-analysis complete; incomplete analysis does not expose partial results.; Ghidra Program checkpoint mode is disabled: closing discards metadata edits; original executable bytes are unchanged. For stock ELF/PE/Mach-O on Linux/macOS, set REA_GHIDRA_CHECKPOINT_DIR to a private absolute directory before starting REA (restart MCP after changing its startup environment).; Cancelling an active Ghidra request terminates its ephemeral database and discards session annotations. The selected target remains open; the next provider query imports the original artifact again.; Default-space addresses use lowercase 0x-prefixed hexadecimal; other address spaces use <percent-encoded-space>:0x<hex>.; This session uses Ghidra 12.2. The bridge is verified against 12.1.4; other 12.x (>=12.1) builds are accepted and the observed version is reported.; Pseudocode is Ghidra decompiler output, not original source and not text-equivalent to Hopper output.; External functions and functions without an analyzable body return null; other decompiler failures remain explicit.
// pseudocode: provider-specific; not original source


longlong FUN_00003308(longlong param_1)

{
  longlong lVar1;
  undefined8 uVar2;
  ulonglong uVar3;
  longlong local_res10;
  undefined8 *local_res18;
  
  uVar3 = 0;
  local_res10 = 0;
  lVar1 = (**(code **)(DAT_0000e8c8 + 0x140))(0xc68,0,&local_res18);
  if (-1 < lVar1) {
    *(ulonglong *)(param_1 + 0x88) = (ulonglong)*(uint *)(param_1 + 0x20);
    local_res10 = *(longlong *)(param_1 + 0x28);
    lVar1 = (*(code *)*local_res18)(local_res18,param_1,param_1 + 0x80,param_1 + 0x88,&local_res10);
    if (-1 < lVar1) {
      if (((*(longlong *)(param_1 + 0x88) == 0) || (local_res10 == 0)) ||
         (((*(byte *)(param_1 + 0x80) & 1) != 0 && (*(longlong *)(param_1 + 0x28) != 0)))) {
        lVar1 = -0x7ffffffffffffffd;
      }
      if (local_res10 == *(longlong *)(param_1 + 0x28)) {
        lVar1 = -0x7ffffffffffffffd;
      }
      if (-1 < lVar1) {
        if (*(longlong *)(param_1 + 0x90) == 0) {
          uVar2 = FUN_0000e2ec(4,*(longlong *)(param_1 + 0x88));
          *(undefined8 *)(param_1 + 0x90) = uVar2;
        }
        if (*(longlong *)(param_1 + 0x88) == 0) {
          return lVar1;
        }
        do {
          *(undefined1 *)(uVar3 + *(longlong *)(param_1 + 0x90)) =
               *(undefined1 *)(uVar3 + local_res10);
          uVar3 = uVar3 + 1;
        } while (uVar3 < *(ulonglong *)(param_1 + 0x88));
        return lVar1;
      }
    }
  }
  FUN_000032d0(param_1);
  return lVar1;
}

