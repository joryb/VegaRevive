// rea decompile_all
// name: FUN_00008318
// address: 0x8318
// body: available
// range: 0x8318-0x839e inclusive
// non_contiguous: false
// provider: Ghidra 12.2 (ghidra)
// analysis_profile: b722ba9b533187cab24b8570d037a38800b27dcb998dd0477927ae67009e267f
// limitations: The session serves operations only after Ghidra reports default auto-analysis complete; incomplete analysis does not expose partial results.; Ghidra Program checkpoint mode is disabled: closing discards metadata edits; original executable bytes are unchanged. For stock ELF/PE/Mach-O on Linux/macOS, set REA_GHIDRA_CHECKPOINT_DIR to a private absolute directory before starting REA (restart MCP after changing its startup environment).; Cancelling an active Ghidra request terminates its ephemeral database and discards session annotations. The selected target remains open; the next provider query imports the original artifact again.; Default-space addresses use lowercase 0x-prefixed hexadecimal; other address spaces use <percent-encoded-space>:0x<hex>.; Ghidra Listing reports a terminal call at 0x839a to 0x7604 FUN_00007604 (external=false, thunk=false, hasNoReturn=false); fallthrough is excluded by Ghidra's flow model. The reason for the terminal flow is not established by this observation.; This session uses Ghidra 12.2. The bridge is verified against 12.1.4; other 12.x (>=12.1) builds are accepted and the observed version is reported.; Pseudocode is Ghidra decompiler output, not original source and not text-equivalent to Hopper output.; External functions and functions without an analyzable body return null; other decompiler failures remain explicit.
// pseudocode: provider-specific; not original source


void FUN_00008318(ushort param_1,ushort param_2,undefined2 param_3,ushort param_4)

{
  uint uVar1;
  longlong lVar2;
  
  lVar2 = FUN_00007d44(4);
  if (*(byte *)(lVar2 + 2) < 3) {
    uVar1 = FUN_000075c0(3);
    uVar1 = uVar1 & CONCAT22(param_3,param_1) | (uint)param_4 << 0x10;
  }
  else {
    uVar1 = FUN_000075c0(3);
    uVar1 = uVar1 & param_1;
  }
  FUN_00007604(3,uVar1 | param_2);
  return;
}

