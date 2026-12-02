// rea decompile_all
// name: FUN_0000968c
// address: 0x968c
// body: available
// range: 0x968c-0x972d inclusive
// non_contiguous: false
// provider: Ghidra 12.2 (ghidra)
// analysis_profile: b722ba9b533187cab24b8570d037a38800b27dcb998dd0477927ae67009e267f
// limitations: The session serves operations only after Ghidra reports default auto-analysis complete; incomplete analysis does not expose partial results.; Ghidra Program checkpoint mode is disabled: closing discards metadata edits; original executable bytes are unchanged. For stock ELF/PE/Mach-O on Linux/macOS, set REA_GHIDRA_CHECKPOINT_DIR to a private absolute directory before starting REA (restart MCP after changing its startup environment).; Cancelling an active Ghidra request terminates its ephemeral database and discards session annotations. The selected target remains open; the next provider query imports the original artifact again.; Default-space addresses use lowercase 0x-prefixed hexadecimal; other address spaces use <percent-encoded-space>:0x<hex>.; This session uses Ghidra 12.2. The bridge is verified against 12.1.4; other 12.x (>=12.1) builds are accepted and the observed version is reported.; Pseudocode is Ghidra decompiler output, not original source and not text-equivalent to Hopper output.; External functions and functions without an analyzable body return null; other decompiler failures remain explicit.
// pseudocode: provider-specific; not original source


void FUN_0000968c(undefined1 param_1,longlong param_2)

{
  int iVar1;
  byte bVar2;
  undefined2 local_res10;
  byte local_res12;
  undefined1 uStackX_13;
  undefined1 uStackX_14;
  undefined1 uStackX_15;
  undefined2 local_res16;
  
  iVar1 = *(int *)(param_2 + 0x354);
  bVar2 = ((*(byte *)(param_2 + 0x17) & 7) - 1) * '\x10';
  if (iVar1 != 0x3f48) {
    if (iVar1 == 27000) {
      bVar2 = bVar2 | 1;
    }
    else if (iVar1 == 0x7e90) {
      bVar2 = bVar2 | 3;
    }
    else if (iVar1 == 54000) {
      bVar2 = bVar2 | 2;
    }
  }
  _local_res12 = CONCAT13(*(undefined1 *)(param_2 + 0x341),
                          CONCAT12(*(undefined1 *)(param_2 + 0x340),CONCAT11(param_1,bVar2)));
  local_res16 = *(undefined2 *)(param_2 + 0x342);
  local_res10 = *(undefined2 *)(param_2 + 0x300);
  FUN_00007dac((longlong)&local_res10,0x32);
  return;
}

