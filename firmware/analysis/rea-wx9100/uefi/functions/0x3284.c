// rea decompile_all
// name: FUN_00003284
// address: 0x3284
// body: available
// range: 0x3284-0x32ce inclusive
// non_contiguous: false
// provider: Ghidra 12.2 (ghidra)
// analysis_profile: b722ba9b533187cab24b8570d037a38800b27dcb998dd0477927ae67009e267f
// limitations: The session serves operations only after Ghidra reports default auto-analysis complete; incomplete analysis does not expose partial results.; Ghidra Program checkpoint mode is disabled: closing discards metadata edits; original executable bytes are unchanged. For stock ELF/PE/Mach-O on Linux/macOS, set REA_GHIDRA_CHECKPOINT_DIR to a private absolute directory before starting REA (restart MCP after changing its startup environment).; Cancelling an active Ghidra request terminates its ephemeral database and discards session annotations. The selected target remains open; the next provider query imports the original artifact again.; Default-space addresses use lowercase 0x-prefixed hexadecimal; other address spaces use <percent-encoded-space>:0x<hex>.; This session uses Ghidra 12.2. The bridge is verified against 12.1.4; other 12.x (>=12.1) builds are accepted and the observed version is reported.; Pseudocode is Ghidra decompiler output, not original source and not text-equivalent to Hopper output.; External functions and functions without an analyzable body return null; other decompiler failures remain explicit.
// pseudocode: provider-specific; not original source


undefined8 FUN_00003284(undefined8 *param_1)

{
  char *pcVar1;
  undefined8 uVar2;
  
  pcVar1 = (char *)*param_1;
  uVar2 = 0x8000000000000002;
  if (pcVar1 != (char *)0x0) {
    if (*pcVar1 != '\x7f') goto LAB_000032b1;
    if (pcVar1[1] != -1) {
      while( true ) {
        if ((*pcVar1 == '\x7f') && (pcVar1[1] == -1)) goto LAB_000032c8;
LAB_000032b1:
        if ((*pcVar1 == '\x02') && (pcVar1[1] == '\x03')) break;
        pcVar1 = pcVar1 + *(ushort *)(pcVar1 + 2);
      }
      uVar2 = 0;
LAB_000032c8:
      *param_1 = pcVar1;
      return uVar2;
    }
  }
  return 0;
}

