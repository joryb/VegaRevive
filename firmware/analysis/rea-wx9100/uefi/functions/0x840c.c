// rea decompile_all
// name: FUN_0000840c
// address: 0x840c
// body: available
// range: 0x840c-0x844b inclusive
// non_contiguous: false
// provider: Ghidra 12.2 (ghidra)
// analysis_profile: b722ba9b533187cab24b8570d037a38800b27dcb998dd0477927ae67009e267f
// limitations: The session serves operations only after Ghidra reports default auto-analysis complete; incomplete analysis does not expose partial results.; Ghidra Program checkpoint mode is disabled: closing discards metadata edits; original executable bytes are unchanged. For stock ELF/PE/Mach-O on Linux/macOS, set REA_GHIDRA_CHECKPOINT_DIR to a private absolute directory before starting REA (restart MCP after changing its startup environment).; Cancelling an active Ghidra request terminates its ephemeral database and discards session annotations. The selected target remains open; the next provider query imports the original artifact again.; Default-space addresses use lowercase 0x-prefixed hexadecimal; other address spaces use <percent-encoded-space>:0x<hex>.; This session uses Ghidra 12.2. The bridge is verified against 12.1.4; other 12.x (>=12.1) builds are accepted and the observed version is reported.; Pseudocode is Ghidra decompiler output, not original source and not text-equivalent to Hopper output.; External functions and functions without an analyzable body return null; other decompiler failures remain explicit.
// pseudocode: provider-specific; not original source


undefined8 FUN_0000840c(int *param_1,uint *param_2)

{
  uint uVar1;
  int iVar2;
  longlong lVar3;
  undefined8 uVar4;
  
  lVar3 = FUN_00007d44(0xb);
  *param_1 = 0;
  *param_2 = 0;
  if (lVar3 == 0) {
    uVar4 = 0;
  }
  else {
    uVar1 = *(uint *)(lVar3 + 4);
    iVar2 = uVar1 << 10;
    *param_1 = iVar2;
    *param_2 = uVar1 >> 0x16;
    uVar4 = CONCAT71((uint7)(uint3)((uint)iVar2 >> 8),1);
  }
  return uVar4;
}

