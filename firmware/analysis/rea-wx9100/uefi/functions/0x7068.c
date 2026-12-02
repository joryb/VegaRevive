// rea decompile_all
// name: FUN_00007068
// address: 0x7068
// body: available
// range: 0x7068-0x7119 inclusive
// non_contiguous: false
// provider: Ghidra 12.2 (ghidra)
// analysis_profile: b722ba9b533187cab24b8570d037a38800b27dcb998dd0477927ae67009e267f
// limitations: The session serves operations only after Ghidra reports default auto-analysis complete; incomplete analysis does not expose partial results.; Ghidra Program checkpoint mode is disabled: closing discards metadata edits; original executable bytes are unchanged. For stock ELF/PE/Mach-O on Linux/macOS, set REA_GHIDRA_CHECKPOINT_DIR to a private absolute directory before starting REA (restart MCP after changing its startup environment).; Cancelling an active Ghidra request terminates its ephemeral database and discards session annotations. The selected target remains open; the next provider query imports the original artifact again.; Default-space addresses use lowercase 0x-prefixed hexadecimal; other address spaces use <percent-encoded-space>:0x<hex>.; This session uses Ghidra 12.2. The bridge is verified against 12.1.4; other 12.x (>=12.1) builds are accepted and the observed version is reported.; Pseudocode is Ghidra decompiler output, not original source and not text-equivalent to Hopper output.; External functions and functions without an analyzable body return null; other decompiler failures remain explicit.
// pseudocode: provider-specific; not original source


ushort FUN_00007068(ushort *param_1,int *param_2)

{
  ushort uVar1;
  uint uVar2;
  longlong lVar3;
  ulonglong uVar4;
  char *pcVar5;
  ushort uVar6;
  
  uVar2 = FUN_000075c0(5);
  uVar6 = (ushort)uVar2 & 0xfff;
  if ((uVar2 & 0xfff) == 0) {
    lVar3 = FUN_00007d44(0x16);
    if (*(byte *)(lVar3 + 3) < 4) {
      uVar6 = 0;
    }
    else {
      uVar6 = *(ushort *)(lVar3 + 4);
    }
    FUN_000083a0(uVar6);
  }
  uVar1 = FUN_00003830();
  *param_2 = 0;
  uVar6 = uVar6 & uVar1;
  pcVar5 = (char *)0x0;
  while (pcVar5 = FUN_000043a0((longlong)pcVar5), pcVar5 != (char *)0x0) {
    if ((*(ushort *)(pcVar5 + 8) & uVar6) != 0) {
      uVar4 = FUN_000099c4((longlong)pcVar5,param_1);
      if ((int)uVar4 == 0) {
        uVar6 = uVar6 & ~*(ushort *)(pcVar5 + 8);
      }
      else if (*param_2 == 0) {
        *param_2 = (int)uVar4;
      }
    }
  }
  return uVar6;
}

