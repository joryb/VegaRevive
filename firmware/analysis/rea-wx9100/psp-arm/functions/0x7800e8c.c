// rea decompile_all
// name: FUN_07800e8c
// address: 0x7800e8c
// body: available
// range: 0x7800e8c-0x7800ee3 inclusive
// non_contiguous: false
// provider: Ghidra 12.2 (ghidra)
// analysis_profile: 7a07be276fe96030c1b1ad8a410b11a688f54a1bbed8a331a5ad85db9b9f2417
// limitations: The session serves operations only after Ghidra reports default auto-analysis complete; incomplete analysis does not expose partial results.; Ghidra Program checkpoint mode is disabled: closing discards metadata edits; original executable bytes are unchanged. For stock ELF/PE/Mach-O on Linux/macOS, set REA_GHIDRA_CHECKPOINT_DIR to a private absolute directory before starting REA (restart MCP after changing its startup environment).; Cancelling an active Ghidra request terminates its ephemeral database and discards session annotations. The selected target remains open; the next provider query imports the original artifact again.; Default-space addresses use lowercase 0x-prefixed hexadecimal; other address spaces use <percent-encoded-space>:0x<hex>.; Headerless raw-binary analysis uses the caller-supplied architecture and entry address; file offset 0 is mapped at that address. Headers are not discovered from file bytes.; Little-endian generic Ghidra languages are used for x86, x86_64, arm, arm64, and NMOS 6502; m68k uses the big-endian 68000 default language, which decodes the 68040 superset. Big-endian ARM, Thumb-only, Cortex-M, 65C02, 65816, separate 68020/68030/CPU32/ColdFire variants, and other processor variants are unsupported in this increment.; Static analysis does not emulate reset vectors, memory-mapped I/O, or firmware boot sequences.; This session uses Ghidra 12.2. The bridge is verified against 12.1.4; other 12.x (>=12.1) builds are accepted and the observed version is reported.; Pseudocode is Ghidra decompiler output, not original source and not text-equivalent to Hopper output.; External functions and functions without an analyzable body return null; other decompiler failures remain explicit.
// pseudocode: provider-specific; not original source


bool FUN_07800e8c(int param_1,uint param_2,uint param_3,uint param_4,uint param_5)

{
  bool bVar1;
  bool bVar2;
  
  if (*(uint *)(param_1 + 4) < param_2) {
    bVar1 = true;
  }
  else if (param_3 < *(uint *)(param_1 + 4)) {
    bVar1 = true;
  }
  else {
    bVar1 = false;
  }
  if (*(uint *)(param_1 + 8) < param_4) {
    bVar2 = true;
  }
  else if (param_5 < *(uint *)(param_1 + 8)) {
    bVar2 = true;
  }
  else {
    bVar2 = false;
  }
  if (bVar1 || bVar2) {
    *(undefined1 *)(param_1 + 1) = 0xff;
  }
  return bVar1 || bVar2;
}

