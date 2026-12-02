// rea decompile_all
// name: FUN_00003f74
// address: 0x3f74
// body: available
// range: 0x3f74-0x3fe2 inclusive
// non_contiguous: false
// provider: Ghidra 12.2 (ghidra)
// analysis_profile: b722ba9b533187cab24b8570d037a38800b27dcb998dd0477927ae67009e267f
// limitations: The session serves operations only after Ghidra reports default auto-analysis complete; incomplete analysis does not expose partial results.; Ghidra Program checkpoint mode is disabled: closing discards metadata edits; original executable bytes are unchanged. For stock ELF/PE/Mach-O on Linux/macOS, set REA_GHIDRA_CHECKPOINT_DIR to a private absolute directory before starting REA (restart MCP after changing its startup environment).; Cancelling an active Ghidra request terminates its ephemeral database and discards session annotations. The selected target remains open; the next provider query imports the original artifact again.; Default-space addresses use lowercase 0x-prefixed hexadecimal; other address spaces use <percent-encoded-space>:0x<hex>.; This session uses Ghidra 12.2. The bridge is verified against 12.1.4; other 12.x (>=12.1) builds are accepted and the observed version is reported.; Pseudocode is Ghidra decompiler output, not original source and not text-equivalent to Hopper output.; External functions and functions without an analyzable body return null; other decompiler failures remain explicit.
// pseudocode: provider-specific; not original source


undefined8 FUN_00003f74(longlong param_1)

{
  byte bVar1;
  ulonglong uVar2;
  char *pcVar3;
  byte bVar4;
  
  bVar4 = 0;
  do {
    uVar2 = FUN_00007d44(0x1b);
    if (*(byte *)(uVar2 + 2) < 4) {
      bVar1 = 2;
    }
    else {
      bVar1 = *(byte *)(uVar2 + 0x2b);
    }
    if (bVar1 <= bVar4) {
      return uVar2 & 0xffffffffffffff00;
    }
    pcVar3 = (char *)0x0;
    do {
      pcVar3 = FUN_00004354(pcVar3);
      if (pcVar3 == (char *)0x0) break;
    } while (pcVar3[0x2d4] != bVar4);
    if (pcVar3 == (char *)0x0) {
      if (*(byte *)(param_1 + 0x2d4) != bVar4) {
        *(byte *)(param_1 + 4) = *(byte *)(param_1 + 4) | 2;
        *(byte *)(param_1 + 0x2d4) = bVar4;
      }
      return 1;
    }
    bVar4 = bVar4 + 1;
  } while( true );
}

