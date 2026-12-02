// rea decompile_all
// name: FUN_00005298
// address: 0x5298
// body: available
// range: 0x5298-0x530a inclusive
// non_contiguous: false
// provider: Ghidra 12.2 (ghidra)
// analysis_profile: b722ba9b533187cab24b8570d037a38800b27dcb998dd0477927ae67009e267f
// limitations: The session serves operations only after Ghidra reports default auto-analysis complete; incomplete analysis does not expose partial results.; Ghidra Program checkpoint mode is disabled: closing discards metadata edits; original executable bytes are unchanged. For stock ELF/PE/Mach-O on Linux/macOS, set REA_GHIDRA_CHECKPOINT_DIR to a private absolute directory before starting REA (restart MCP after changing its startup environment).; Cancelling an active Ghidra request terminates its ephemeral database and discards session annotations. The selected target remains open; the next provider query imports the original artifact again.; Default-space addresses use lowercase 0x-prefixed hexadecimal; other address spaces use <percent-encoded-space>:0x<hex>.; This session uses Ghidra 12.2. The bridge is verified against 12.1.4; other 12.x (>=12.1) builds are accepted and the observed version is reported.; Pseudocode is Ghidra decompiler output, not original source and not text-equivalent to Hopper output.; External functions and functions without an analyzable body return null; other decompiler failures remain explicit.
// pseudocode: provider-specific; not original source


undefined8 FUN_00005298(ushort param_1,undefined1 *param_2,char param_3)

{
  undefined8 uVar1;
  char *pcVar2;
  
  if (param_1 == 0) {
    pcVar2 = (char *)0x0;
    while (pcVar2 = FUN_000043a0((longlong)pcVar2), pcVar2 != (char *)0x0) {
      uVar1 = FUN_0000530c((longlong)pcVar2,param_2,param_3);
      if ((int)uVar1 != 0) {
        return uVar1;
      }
    }
    uVar1 = 0;
  }
  else {
    pcVar2 = FUN_00004298(param_1);
    uVar1 = FUN_0000530c((longlong)pcVar2,param_2,param_3);
  }
  return uVar1;
}

