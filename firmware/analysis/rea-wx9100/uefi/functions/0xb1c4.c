// rea decompile_all
// name: FUN_0000b1c4
// address: 0xb1c4
// body: available
// range: 0xb1c4-0xb209 inclusive
// non_contiguous: false
// provider: Ghidra 12.2 (ghidra)
// analysis_profile: b722ba9b533187cab24b8570d037a38800b27dcb998dd0477927ae67009e267f
// limitations: The session serves operations only after Ghidra reports default auto-analysis complete; incomplete analysis does not expose partial results.; Ghidra Program checkpoint mode is disabled: closing discards metadata edits; original executable bytes are unchanged. For stock ELF/PE/Mach-O on Linux/macOS, set REA_GHIDRA_CHECKPOINT_DIR to a private absolute directory before starting REA (restart MCP after changing its startup environment).; Cancelling an active Ghidra request terminates its ephemeral database and discards session annotations. The selected target remains open; the next provider query imports the original artifact again.; Default-space addresses use lowercase 0x-prefixed hexadecimal; other address spaces use <percent-encoded-space>:0x<hex>.; Ghidra Listing reports a terminal call at 0xb205 to 0x9730 FUN_00009730 (external=false, thunk=false, hasNoReturn=false); fallthrough is excluded by Ghidra's flow model. The reason for the terminal flow is not established by this observation.; This session uses Ghidra 12.2. The bridge is verified against 12.1.4; other 12.x (>=12.1) builds are accepted and the observed version is reported.; Pseudocode is Ghidra decompiler output, not original source and not text-equivalent to Hopper output.; External functions and functions without an analyzable body return null; other decompiler failures remain explicit.
// pseudocode: provider-specific; not original source


void FUN_0000b1c4(longlong param_1)

{
  byte bVar1;
  byte *pbVar2;
  ulonglong uVar3;
  
  bVar1 = 0;
  if (*(char *)(param_1 + 0x341) != '\0') {
    uVar3 = (ulonglong)*(byte *)(param_1 + 0x341);
    pbVar2 = (byte *)(param_1 + 0x3b8);
    do {
      if (bVar1 < *pbVar2) {
        bVar1 = *pbVar2;
      }
      pbVar2 = pbVar2 + 1;
      uVar3 = uVar3 - 1;
    } while (uVar3 != 0);
  }
  *(byte *)(param_1 + 0x35c) = bVar1;
  FUN_00009730('\v',param_1);
  return;
}

