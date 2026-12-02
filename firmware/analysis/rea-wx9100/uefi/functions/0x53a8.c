// rea decompile_all
// name: FUN_000053a8
// address: 0x53a8
// body: available
// range: 0x53a8-0x5472 inclusive
// non_contiguous: false
// provider: Ghidra 12.2 (ghidra)
// analysis_profile: b722ba9b533187cab24b8570d037a38800b27dcb998dd0477927ae67009e267f
// limitations: The session serves operations only after Ghidra reports default auto-analysis complete; incomplete analysis does not expose partial results.; Ghidra Program checkpoint mode is disabled: closing discards metadata edits; original executable bytes are unchanged. For stock ELF/PE/Mach-O on Linux/macOS, set REA_GHIDRA_CHECKPOINT_DIR to a private absolute directory before starting REA (restart MCP after changing its startup environment).; Cancelling an active Ghidra request terminates its ephemeral database and discards session annotations. The selected target remains open; the next provider query imports the original artifact again.; Default-space addresses use lowercase 0x-prefixed hexadecimal; other address spaces use <percent-encoded-space>:0x<hex>.; This session uses Ghidra 12.2. The bridge is verified against 12.1.4; other 12.x (>=12.1) builds are accepted and the observed version is reported.; Pseudocode is Ghidra decompiler output, not original source and not text-equivalent to Hopper output.; External functions and functions without an analyzable body return null; other decompiler failures remain explicit.
// pseudocode: provider-specific; not original source


longlong FUN_000053a8(ushort param_1,int *param_2,ushort param_3)

{
  int iVar1;
  bool bVar2;
  char *pcVar3;
  uint7 uVar5;
  uint7 extraout_var;
  undefined8 uVar4;
  char *pcVar6;
  ulonglong uVar7;
  
  pcVar3 = FUN_00004298(param_1);
  uVar5 = 1;
  if ((param_3 < 0x101) && (bVar2 = FUN_000056e0(param_2), uVar5 = extraout_var, bVar2)) {
    *(ushort *)(pcVar3 + 0x148) = *(ushort *)(pcVar3 + 0x148) & 0xfffd | 4;
    if (param_3 != 0) {
      pcVar6 = pcVar3 + 0x28;
      uVar7 = (ulonglong)param_3;
      do {
        iVar1 = *param_2;
        param_2 = (int *)((longlong)param_2 + 1);
        *pcVar6 = (char)iVar1;
        pcVar6 = pcVar6 + 1;
        uVar7 = uVar7 - 1;
      } while (uVar7 != 0);
    }
    if (((*(ushort *)(pcVar3 + 0xc) & 0xff) == 0x14) || ((*(ushort *)(pcVar3 + 0xc) & 0xff) == 0xe))
    {
      FUN_00007d44(6);
      uVar4 = FUN_000083cc(~(uint)*(ushort *)(pcVar3 + 8),(uint)*(ushort *)(pcVar3 + 8));
    }
    else {
      FUN_000083cc(~(uint)*(ushort *)(pcVar3 + 8),(uint)*(ushort *)(pcVar3 + 8));
      uVar4 = FUN_00005714((longlong)pcVar3);
    }
    return CONCAT71((int7)((ulonglong)uVar4 >> 8),1);
  }
  return (ulonglong)uVar5 << 8;
}

