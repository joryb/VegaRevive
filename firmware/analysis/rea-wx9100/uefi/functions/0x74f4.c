// rea decompile_all
// name: FUN_000074f4
// address: 0x74f4
// body: available
// range: 0x74f4-0x7575 inclusive
// non_contiguous: false
// provider: Ghidra 12.2 (ghidra)
// analysis_profile: b722ba9b533187cab24b8570d037a38800b27dcb998dd0477927ae67009e267f
// limitations: The session serves operations only after Ghidra reports default auto-analysis complete; incomplete analysis does not expose partial results.; Ghidra Program checkpoint mode is disabled: closing discards metadata edits; original executable bytes are unchanged. For stock ELF/PE/Mach-O on Linux/macOS, set REA_GHIDRA_CHECKPOINT_DIR to a private absolute directory before starting REA (restart MCP after changing its startup environment).; Cancelling an active Ghidra request terminates its ephemeral database and discards session annotations. The selected target remains open; the next provider query imports the original artifact again.; Default-space addresses use lowercase 0x-prefixed hexadecimal; other address spaces use <percent-encoded-space>:0x<hex>.; This session uses Ghidra 12.2. The bridge is verified against 12.1.4; other 12.x (>=12.1) builds are accepted and the observed version is reported.; Pseudocode is Ghidra decompiler output, not original source and not text-equivalent to Hopper output.; External functions and functions without an analyzable body return null; other decompiler failures remain explicit.
// pseudocode: provider-specific; not original source


undefined8 FUN_000074f4(ushort param_1)

{
  uint uVar1;
  undefined8 uVar2;
  char *pcVar3;
  ushort uVar4;
  ushort local_res10 [4];
  ushort local_res18 [4];
  ushort local_res20 [4];
  
  uVar2 = FUN_0000867c(local_res10,local_res18,local_res20);
  if ((char)uVar2 != '\0') {
    uVar4 = local_res18[0];
    if ((local_res18[0] < param_1) && (uVar4 = param_1, local_res10[0] <= param_1)) {
      uVar4 = local_res10[0];
    }
    uVar1 = FUN_000075c0(2);
    FUN_00007604(2,uVar1 & 0xffff00ff | (uint)uVar4 << 8);
    pcVar3 = FUN_00004298(2);
    uVar2 = 0;
    if (pcVar3 != (char *)0x0) {
      uVar2 = FUN_00009730('\x04',(longlong)pcVar3);
    }
    uVar2 = CONCAT71((int7)((ulonglong)uVar2 >> 8),1);
  }
  return uVar2;
}

