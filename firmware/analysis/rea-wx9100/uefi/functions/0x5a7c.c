// rea decompile_all
// name: FUN_00005a7c
// address: 0x5a7c
// body: available
// range: 0x5a7c-0x5b2f inclusive
// non_contiguous: false
// provider: Ghidra 12.2 (ghidra)
// analysis_profile: b722ba9b533187cab24b8570d037a38800b27dcb998dd0477927ae67009e267f
// limitations: The session serves operations only after Ghidra reports default auto-analysis complete; incomplete analysis does not expose partial results.; Ghidra Program checkpoint mode is disabled: closing discards metadata edits; original executable bytes are unchanged. For stock ELF/PE/Mach-O on Linux/macOS, set REA_GHIDRA_CHECKPOINT_DIR to a private absolute directory before starting REA (restart MCP after changing its startup environment).; Cancelling an active Ghidra request terminates its ephemeral database and discards session annotations. The selected target remains open; the next provider query imports the original artifact again.; Default-space addresses use lowercase 0x-prefixed hexadecimal; other address spaces use <percent-encoded-space>:0x<hex>.; This session uses Ghidra 12.2. The bridge is verified against 12.1.4; other 12.x (>=12.1) builds are accepted and the observed version is reported.; Pseudocode is Ghidra decompiler output, not original source and not text-equivalent to Hopper output.; External functions and functions without an analyzable body return null; other decompiler failures remain explicit.
// pseudocode: provider-specific; not original source


void FUN_00005a7c(longlong param_1)

{
  longlong lVar1;
  ushort *puVar2;
  byte bVar3;
  undefined4 *puVar4;
  longlong lVar5;
  
  *(undefined1 *)(param_1 + 0x2b4) = 1;
  if ((*(byte *)(param_1 + 0x148) & 4) == 0) {
    lVar1 = FUN_00007d44(0x1b);
    bVar3 = *(byte *)(lVar1 + 0x20);
    if (*(char *)(lVar1 + 0x20) == '\0') {
      bVar3 = 0x55;
    }
    puVar2 = FUN_00009c54((ushort)bVar3,'\0');
    puVar4 = (undefined4 *)(param_1 + 0x168);
    lVar5 = 7;
    lVar1 = (longlong)puVar2 - (longlong)puVar4;
    do {
      *puVar4 = *(undefined4 *)(lVar1 + (longlong)puVar4);
      puVar4 = puVar4 + 1;
      lVar5 = lVar5 + -1;
    } while (lVar5 != 0);
  }
  else {
    FUN_00005b30(param_1 + 0x28,param_1);
    if ((*(short *)(param_1 + 0x3a) == 0x401) && ((*(byte *)(param_1 + 0x40) & 1) == 0)) {
      *(undefined1 *)(param_1 + 0x2b6) = 1;
    }
    else {
      *(undefined1 *)(param_1 + 0x2b6) = 2;
    }
    FUN_00009ed0(*(ushort *)(param_1 + 0x16a),*(ushort *)(param_1 + 0x16e));
  }
  *(undefined1 *)(param_1 + 0x2b5) = 2;
  return;
}

