// rea decompile_all
// name: FUN_0000a350
// address: 0xa350
// body: available
// range: 0xa350-0xa3eb inclusive
// non_contiguous: false
// provider: Ghidra 12.2 (ghidra)
// analysis_profile: b722ba9b533187cab24b8570d037a38800b27dcb998dd0477927ae67009e267f
// limitations: The session serves operations only after Ghidra reports default auto-analysis complete; incomplete analysis does not expose partial results.; Ghidra Program checkpoint mode is disabled: closing discards metadata edits; original executable bytes are unchanged. For stock ELF/PE/Mach-O on Linux/macOS, set REA_GHIDRA_CHECKPOINT_DIR to a private absolute directory before starting REA (restart MCP after changing its startup environment).; Cancelling an active Ghidra request terminates its ephemeral database and discards session annotations. The selected target remains open; the next provider query imports the original artifact again.; Default-space addresses use lowercase 0x-prefixed hexadecimal; other address spaces use <percent-encoded-space>:0x<hex>.; This session uses Ghidra 12.2. The bridge is verified against 12.1.4; other 12.x (>=12.1) builds are accepted and the observed version is reported.; Pseudocode is Ghidra decompiler output, not original source and not text-equivalent to Hopper output.; External functions and functions without an analyzable body return null; other decompiler failures remain explicit.
// pseudocode: provider-specific; not original source


uint FUN_0000a350(ushort param_1)

{
  char cVar1;
  longlong lVar2;
  uint uVar3;
  uint local_res8 [2];
  int local_res10 [2];
  int local_res18 [2];
  uint local_res20 [2];
  
  lVar2 = DAT_0000e7e8;
  local_res10[0] = 0;
  cVar1 = (char)(param_1 & 3);
  FUN_0000840c(local_res18,local_res20);
  uVar3 = ((uint)param_1 + local_res18[0] | 0x80000003) >> 2;
  FUN_00006dbc(*(longlong *)(lVar2 + 0x50),uVar3,local_res8);
  if ((param_1 & 3) != 0) {
    local_res8[0] = local_res8[0] >> cVar1 * '\b';
    FUN_00006dbc(*(longlong *)(lVar2 + 0x50),uVar3 + 1,local_res10);
    local_res8[0] = local_res8[0] + (local_res10[0] << (cVar1 * -8 + 0x20U & 0x1f));
  }
  return local_res8[0];
}

