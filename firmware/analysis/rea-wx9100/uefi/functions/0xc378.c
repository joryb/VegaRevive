// rea decompile_all
// name: switchD_0000ca98::caseD_0
// address: 0xc378
// body: available
// range: 0xc378-0xc40f inclusive
// non_contiguous: false
// provider: Ghidra 12.2 (ghidra)
// analysis_profile: b722ba9b533187cab24b8570d037a38800b27dcb998dd0477927ae67009e267f
// limitations: The session serves operations only after Ghidra reports default auto-analysis complete; incomplete analysis does not expose partial results.; Ghidra Program checkpoint mode is disabled: closing discards metadata edits; original executable bytes are unchanged. For stock ELF/PE/Mach-O on Linux/macOS, set REA_GHIDRA_CHECKPOINT_DIR to a private absolute directory before starting REA (restart MCP after changing its startup environment).; Cancelling an active Ghidra request terminates its ephemeral database and discards session annotations. The selected target remains open; the next provider query imports the original artifact again.; Default-space addresses use lowercase 0x-prefixed hexadecimal; other address spaces use <percent-encoded-space>:0x<hex>.; This session uses Ghidra 12.2. The bridge is verified against 12.1.4; other 12.x (>=12.1) builds are accepted and the observed version is reported.; Pseudocode is Ghidra decompiler output, not original source and not text-equivalent to Hopper output.; External functions and functions without an analyzable body return null; other decompiler failures remain explicit.
// pseudocode: provider-specific; not original source


void switchD_0000ca98::caseD_0(longlong *param_1)

{
  ushort uVar1;
  uint uVar2;
  
  uVar2 = (uint)*(ushort *)((longlong)param_1 + 0x52) + (uint)*(ushort *)((longlong)param_1 + 0x2c);
  *(uint *)(param_1 + 4) = uVar2;
  uVar1 = *(ushort *)((longlong)param_1 + 0x46) >> 9 & 3;
  if (uVar1 == 0) {
    if (*(byte *)((longlong)param_1 + 0x4f) == 0) {
      if (uVar2 == 0) {
        *(int *)((longlong)param_1 + 0x14) = *(int *)((longlong)param_1 + 0x14) << 2;
      }
      FUN_00006f00(*(longlong *)(*param_1 + 8),uVar2,(ulonglong)*(uint *)((longlong)param_1 + 0x14))
      ;
    }
    else {
      *(uint *)(param_1 + 5) = *(byte *)((longlong)param_1 + 0x4f) + 0x80;
      FUN_0000c2c8((longlong)param_1);
    }
  }
  else if (uVar1 == 1) {
    (**(code **)((ulonglong)(*(byte *)((longlong)param_1 + 0x51) >> 3 & 7) * 8 + 0x260))();
  }
  else if (uVar1 == 2) {
    (**(code **)((ulonglong)(*(byte *)((longlong)param_1 + 0x51) >> 3 & 7) * 8 + 0x2e0))();
  }
  return;
}

