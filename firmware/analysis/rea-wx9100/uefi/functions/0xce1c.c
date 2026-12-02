// rea decompile_all
// name: FUN_0000ce1c
// address: 0xce1c
// body: available
// range: 0xce1c-0xce84 inclusive
// non_contiguous: false
// provider: Ghidra 12.2 (ghidra)
// analysis_profile: b722ba9b533187cab24b8570d037a38800b27dcb998dd0477927ae67009e267f
// limitations: The session serves operations only after Ghidra reports default auto-analysis complete; incomplete analysis does not expose partial results.; Ghidra Program checkpoint mode is disabled: closing discards metadata edits; original executable bytes are unchanged. For stock ELF/PE/Mach-O on Linux/macOS, set REA_GHIDRA_CHECKPOINT_DIR to a private absolute directory before starting REA (restart MCP after changing its startup environment).; Cancelling an active Ghidra request terminates its ephemeral database and discards session annotations. The selected target remains open; the next provider query imports the original artifact again.; Default-space addresses use lowercase 0x-prefixed hexadecimal; other address spaces use <percent-encoded-space>:0x<hex>.; This session uses Ghidra 12.2. The bridge is verified against 12.1.4; other 12.x (>=12.1) builds are accepted and the observed version is reported.; Pseudocode is Ghidra decompiler output, not original source and not text-equivalent to Hopper output.; External functions and functions without an analyzable body return null; other decompiler failures remain explicit.
// pseudocode: provider-specific; not original source


void FUN_0000ce1c(longlong param_1)

{
  uint uVar1;
  uint uVar2;
  ulonglong uVar3;
  
  FUN_0000c6f0(param_1);
  uVar3 = (ulonglong)*(byte *)(param_1 + 0x43);
  *(uint *)(param_1 + 0x10) = *(uint *)(param_1 + 0x10) >> (*(byte *)(uVar3 + 0x490) & 0x1f);
  uVar2 = *(uint *)(uVar3 * 4 + 0x470) & *(uint *)(param_1 + 0x10);
  *(uint *)(param_1 + 0x10) = uVar2;
  *(uint *)(param_1 + 0x14) =
       *(uint *)(param_1 + 0x14) >> (*(byte *)((ulonglong)*(byte *)(param_1 + 0x42) + 0x498) & 0x1f)
  ;
  uVar1 = *(uint *)(uVar3 * 4 + 0x470) & *(uint *)(param_1 + 0x14);
  *(uint *)(param_1 + 0x14) = uVar1;
  if (uVar1 == uVar2) {
    *(undefined1 *)(param_1 + 0x48) = 1;
  }
  else {
    *(byte *)(param_1 + 0x48) = ~-(uVar1 < uVar2) & 2;
  }
  return;
}

