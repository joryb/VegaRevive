// rea decompile_all
// name: FUN_0000b20c
// address: 0xb20c
// body: available
// range: 0xb20c-0xb25f inclusive
// non_contiguous: false
// provider: Ghidra 12.2 (ghidra)
// analysis_profile: b722ba9b533187cab24b8570d037a38800b27dcb998dd0477927ae67009e267f
// limitations: The session serves operations only after Ghidra reports default auto-analysis complete; incomplete analysis does not expose partial results.; Ghidra Program checkpoint mode is disabled: closing discards metadata edits; original executable bytes are unchanged. For stock ELF/PE/Mach-O on Linux/macOS, set REA_GHIDRA_CHECKPOINT_DIR to a private absolute directory before starting REA (restart MCP after changing its startup environment).; Cancelling an active Ghidra request terminates its ephemeral database and discards session annotations. The selected target remains open; the next provider query imports the original artifact again.; Default-space addresses use lowercase 0x-prefixed hexadecimal; other address spaces use <percent-encoded-space>:0x<hex>.; This session uses Ghidra 12.2. The bridge is verified against 12.1.4; other 12.x (>=12.1) builds are accepted and the observed version is reported.; Pseudocode is Ghidra decompiler output, not original source and not text-equivalent to Hopper output.; External functions and functions without an analyzable body return null; other decompiler failures remain explicit.
// pseudocode: provider-specific; not original source


void FUN_0000b20c(byte param_1,longlong param_2)

{
  byte bVar1;
  byte bVar2;
  
  if (param_1 == 0) {
    bVar1 = *(byte *)(param_2 + 0x3c4);
LAB_0000b219:
    bVar1 = bVar1 & 0xf;
  }
  else {
    if (param_1 == 1) {
      bVar1 = *(byte *)(param_2 + 0x3c4);
    }
    else {
      bVar1 = *(byte *)(param_2 + 0x3c5);
      if (param_1 == 2) goto LAB_0000b219;
    }
    bVar1 = bVar1 >> 4;
  }
  bVar2 = (bVar1 & 0xc) * '\x02';
  if (0x17 < bVar2) {
    bVar2 = bVar2 | 0x20;
  }
  bVar2 = bVar2 | bVar1 & 3;
  if (2 < (bVar1 & 3)) {
    bVar2 = bVar2 | 4;
  }
  *(byte *)((ulonglong)param_1 + 0x3b8 + param_2) = bVar2;
  return;
}

