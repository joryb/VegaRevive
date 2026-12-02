// rea decompile_all
// name: FUN_0000273c
// address: 0x273c
// body: available
// range: 0x273c-0x27f9 inclusive
// non_contiguous: false
// provider: Ghidra 12.2 (ghidra)
// analysis_profile: b722ba9b533187cab24b8570d037a38800b27dcb998dd0477927ae67009e267f
// limitations: The session serves operations only after Ghidra reports default auto-analysis complete; incomplete analysis does not expose partial results.; Ghidra Program checkpoint mode is disabled: closing discards metadata edits; original executable bytes are unchanged. For stock ELF/PE/Mach-O on Linux/macOS, set REA_GHIDRA_CHECKPOINT_DIR to a private absolute directory before starting REA (restart MCP after changing its startup environment).; Cancelling an active Ghidra request terminates its ephemeral database and discards session annotations. The selected target remains open; the next provider query imports the original artifact again.; Default-space addresses use lowercase 0x-prefixed hexadecimal; other address spaces use <percent-encoded-space>:0x<hex>.; This session uses Ghidra 12.2. The bridge is verified against 12.1.4; other 12.x (>=12.1) builds are accepted and the observed version is reported.; Pseudocode is Ghidra decompiler output, not original source and not text-equivalent to Hopper output.; External functions and functions without an analyzable body return null; other decompiler failures remain explicit.
// pseudocode: provider-specific; not original source


void FUN_0000273c(longlong param_1)

{
  undefined4 uVar1;
  longlong lVar2;
  undefined8 uVar3;
  
  if ((*(longlong *)(param_1 + 0x88) == 0) || (*(longlong *)(param_1 + 0x90) == 0)) {
    lVar2 = FUN_00003308(param_1);
    if (-1 < lVar2) {
      uVar3 = FUN_000053a8(*(ushort *)(param_1 + 0x74),*(int **)(param_1 + 0x90),
                           *(ushort *)(param_1 + 0x88));
      if ((char)uVar3 == '\0') {
        FUN_000032d0(param_1);
        lVar2 = -0x7ffffffffffffffd;
      }
    }
    if (lVar2 != 0) {
      *(undefined8 *)(param_1 + 0x38) = *(undefined8 *)(param_1 + 0x28);
      uVar1 = *(undefined4 *)(param_1 + 0x20);
      goto LAB_000027bb;
    }
  }
  *(undefined8 *)(param_1 + 0x38) = *(undefined8 *)(param_1 + 0x90);
  uVar1 = *(undefined4 *)(param_1 + 0x88);
LAB_000027bb:
  *(undefined4 *)(param_1 + 0x30) = uVar1;
  lVar2 = (**(code **)(DAT_0000e8c8 + 0x148))(param_1,0xc38,(undefined4 *)(param_1 + 0x30),0);
  if (lVar2 < 0) {
    *(undefined1 *)(param_1 + 0x70) = 1;
    *(undefined1 *)(param_1 + 0x71) = 0;
  }
  else {
    *(undefined1 *)(param_1 + 0x7c) = 1;
  }
  return;
}

