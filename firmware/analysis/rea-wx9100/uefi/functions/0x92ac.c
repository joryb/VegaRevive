// rea decompile_all
// name: FUN_000092ac
// address: 0x92ac
// body: available
// range: 0x92ac-0x9320 inclusive
// non_contiguous: false
// provider: Ghidra 12.2 (ghidra)
// analysis_profile: b722ba9b533187cab24b8570d037a38800b27dcb998dd0477927ae67009e267f
// limitations: The session serves operations only after Ghidra reports default auto-analysis complete; incomplete analysis does not expose partial results.; Ghidra Program checkpoint mode is disabled: closing discards metadata edits; original executable bytes are unchanged. For stock ELF/PE/Mach-O on Linux/macOS, set REA_GHIDRA_CHECKPOINT_DIR to a private absolute directory before starting REA (restart MCP after changing its startup environment).; Cancelling an active Ghidra request terminates its ephemeral database and discards session annotations. The selected target remains open; the next provider query imports the original artifact again.; Default-space addresses use lowercase 0x-prefixed hexadecimal; other address spaces use <percent-encoded-space>:0x<hex>.; This session uses Ghidra 12.2. The bridge is verified against 12.1.4; other 12.x (>=12.1) builds are accepted and the observed version is reported.; Pseudocode is Ghidra decompiler output, not original source and not text-equivalent to Hopper output.; External functions and functions without an analyzable body return null; other decompiler failures remain explicit.
// pseudocode: provider-specific; not original source


undefined8 FUN_000092ac(longlong param_1)

{
  if ((param_1 != 0) && (*(char *)(param_1 + 0x10c) != '\0')) {
    if (*(longlong *)(param_1 + 0x90) != 0) {
      (**(code **)(DAT_0000e8c8 + 0x48))();
    }
    if (*(longlong *)(param_1 + 0xc0) != 0) {
      (**(code **)(DAT_0000e8c8 + 0x48))();
    }
    if (*(longlong *)(param_1 + 0x40) != 0) {
      if (*(longlong *)(*(longlong *)(param_1 + 0x40) + 8) != 0) {
        (**(code **)(DAT_0000e8c8 + 0x48))();
      }
      (**(code **)(DAT_0000e8c8 + 0x48))(*(undefined8 *)(param_1 + 0x40));
    }
  }
  return 0;
}

