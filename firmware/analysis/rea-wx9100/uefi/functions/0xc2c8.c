// rea decompile_all
// name: FUN_0000c2c8
// address: 0xc2c8
// body: available
// range: 0xc2c8-0xc375 inclusive
// non_contiguous: false
// provider: Ghidra 12.2 (ghidra)
// analysis_profile: b722ba9b533187cab24b8570d037a38800b27dcb998dd0477927ae67009e267f
// limitations: The session serves operations only after Ghidra reports default auto-analysis complete; incomplete analysis does not expose partial results.; Ghidra Program checkpoint mode is disabled: closing discards metadata edits; original executable bytes are unchanged. For stock ELF/PE/Mach-O on Linux/macOS, set REA_GHIDRA_CHECKPOINT_DIR to a private absolute directory before starting REA (restart MCP after changing its startup environment).; Cancelling an active Ghidra request terminates its ephemeral database and discards session annotations. The selected target remains open; the next provider query imports the original artifact again.; Default-space addresses use lowercase 0x-prefixed hexadecimal; other address spaces use <percent-encoded-space>:0x<hex>.; This session uses Ghidra 12.2. The bridge is verified against 12.1.4; other 12.x (>=12.1) builds are accepted and the observed version is reported.; Pseudocode is Ghidra decompiler output, not original source and not text-equivalent to Hopper output.; External functions and functions without an analyzable body return null; other decompiler failures remain explicit.
// pseudocode: provider-specific; not original source


undefined4 FUN_0000c2c8(longlong param_1)

{
  byte bVar1;
  byte *pbVar2;
  
  bVar1 = **(byte **)(param_1 + 0x32);
  while( true ) {
    if (bVar1 == 0) {
      return 0;
    }
    pbVar2 = *(byte **)(param_1 + 0x32);
    if ((*pbVar2 == 1) && ((uint)pbVar2[1] == *(uint *)(param_1 + 0x28))) break;
    bVar1 = *(byte *)((ulonglong)*pbVar2 * 9 + 0x4a8);
    *(byte **)(param_1 + 0x32) = pbVar2 + bVar1;
    bVar1 = pbVar2[bVar1];
  }
  pbVar2 = pbVar2 + *(byte *)((ulonglong)*pbVar2 * 9 + 0x4a8);
  while (*(byte **)(param_1 + 0x32) = pbVar2, *pbVar2 != 9) {
    (**(code **)((ulonglong)*pbVar2 * 9 + 0x4a0))(param_1);
    pbVar2 = *(byte **)(param_1 + 0x32) +
             *(byte *)((ulonglong)**(byte **)(param_1 + 0x32) * 9 + 0x4a8);
  }
  *(longlong *)(param_1 + 0x32) =
       *(longlong *)(param_1 + 0x32) + (1 - (ulonglong)*(ushort *)(pbVar2 + 1));
  return *(undefined4 *)(param_1 + 0x28);
}

