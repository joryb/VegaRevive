// rea decompile_all
// name: FUN_0000467c
// address: 0x467c
// body: available
// range: 0x467c-0x4704 inclusive
// non_contiguous: false
// provider: Ghidra 12.2 (ghidra)
// analysis_profile: b722ba9b533187cab24b8570d037a38800b27dcb998dd0477927ae67009e267f
// limitations: The session serves operations only after Ghidra reports default auto-analysis complete; incomplete analysis does not expose partial results.; Ghidra Program checkpoint mode is disabled: closing discards metadata edits; original executable bytes are unchanged. For stock ELF/PE/Mach-O on Linux/macOS, set REA_GHIDRA_CHECKPOINT_DIR to a private absolute directory before starting REA (restart MCP after changing its startup environment).; Cancelling an active Ghidra request terminates its ephemeral database and discards session annotations. The selected target remains open; the next provider query imports the original artifact again.; Default-space addresses use lowercase 0x-prefixed hexadecimal; other address spaces use <percent-encoded-space>:0x<hex>.; This session uses Ghidra 12.2. The bridge is verified against 12.1.4; other 12.x (>=12.1) builds are accepted and the observed version is reported.; Pseudocode is Ghidra decompiler output, not original source and not text-equivalent to Hopper output.; External functions and functions without an analyzable body return null; other decompiler failures remain explicit.
// pseudocode: provider-specific; not original source


undefined4 FUN_0000467c(ushort param_1)

{
  char *pcVar1;
  undefined4 uVar2;
  
  pcVar1 = FUN_00004298(param_1);
  if (pcVar1 == (char *)0x0) {
    uVar2 = 0;
  }
  else if (param_1 == 2) {
    uVar2 = 0x48;
  }
  else if (param_1 == 8) {
    uVar2 = 0x210;
  }
  else if (param_1 == 0x80) {
    uVar2 = 0x220;
  }
  else if (param_1 == 0x200) {
    uVar2 = 0x230;
  }
  else if (param_1 == 0x400) {
    uVar2 = 0x240;
  }
  else if (param_1 == 0x800) {
    uVar2 = 0x250;
  }
  else {
    uVar2 = 0;
    if (param_1 == 0x40) {
      uVar2 = 0x260;
    }
  }
  return uVar2;
}

