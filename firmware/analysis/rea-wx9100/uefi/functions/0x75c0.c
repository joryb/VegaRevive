// rea decompile_all
// name: FUN_000075c0
// address: 0x75c0
// body: available
// range: 0x75c0-0x7600 inclusive
// non_contiguous: false
// provider: Ghidra 12.2 (ghidra)
// analysis_profile: b722ba9b533187cab24b8570d037a38800b27dcb998dd0477927ae67009e267f
// limitations: The session serves operations only after Ghidra reports default auto-analysis complete; incomplete analysis does not expose partial results.; Ghidra Program checkpoint mode is disabled: closing discards metadata edits; original executable bytes are unchanged. For stock ELF/PE/Mach-O on Linux/macOS, set REA_GHIDRA_CHECKPOINT_DIR to a private absolute directory before starting REA (restart MCP after changing its startup environment).; Cancelling an active Ghidra request terminates its ephemeral database and discards session annotations. The selected target remains open; the next provider query imports the original artifact again.; Default-space addresses use lowercase 0x-prefixed hexadecimal; other address spaces use <percent-encoded-space>:0x<hex>.; This session uses Ghidra 12.2. The bridge is verified against 12.1.4; other 12.x (>=12.1) builds are accepted and the observed version is reported.; Pseudocode is Ghidra decompiler output, not original source and not text-equivalent to Hopper output.; External functions and functions without an analyzable body return null; other decompiler failures remain explicit.
// pseudocode: provider-specific; not original source


undefined4 FUN_000075c0(ushort param_1)

{
  longlong lVar1;
  uint uVar2;
  undefined4 local_res10 [6];
  
  uVar2 = (uint)param_1;
  lVar1 = FUN_00007d44(4);
  if (*(byte *)(lVar1 + 2) < 3) {
    local_res10[0] = 0;
  }
  else {
    FUN_00006dbc(*(longlong *)(DAT_0000e7e8 + 0x50),(uVar2 & 0xffff) + *(int *)(lVar1 + 0x18),
                 local_res10);
  }
  return local_res10[0];
}

