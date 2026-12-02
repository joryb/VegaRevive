// rea decompile_all
// name: FUN_00003740
// address: 0x3740
// body: available
// range: 0x3740-0x382f inclusive
// non_contiguous: false
// provider: Ghidra 12.2 (ghidra)
// analysis_profile: b722ba9b533187cab24b8570d037a38800b27dcb998dd0477927ae67009e267f
// limitations: The session serves operations only after Ghidra reports default auto-analysis complete; incomplete analysis does not expose partial results.; Ghidra Program checkpoint mode is disabled: closing discards metadata edits; original executable bytes are unchanged. For stock ELF/PE/Mach-O on Linux/macOS, set REA_GHIDRA_CHECKPOINT_DIR to a private absolute directory before starting REA (restart MCP after changing its startup environment).; Cancelling an active Ghidra request terminates its ephemeral database and discards session annotations. The selected target remains open; the next provider query imports the original artifact again.; Default-space addresses use lowercase 0x-prefixed hexadecimal; other address spaces use <percent-encoded-space>:0x<hex>.; Ghidra Listing reports a terminal call at 0x382b to 0x3830 FUN_00003830 (external=false, thunk=false, hasNoReturn=false); fallthrough is excluded by Ghidra's flow model. The reason for the terminal flow is not established by this observation.; This session uses Ghidra 12.2. The bridge is verified against 12.1.4; other 12.x (>=12.1) builds are accepted and the observed version is reported.; Pseudocode is Ghidra decompiler output, not original source and not text-equivalent to Hopper output.; External functions and functions without an analyzable body return null; other decompiler failures remain explicit.
// pseudocode: provider-specific; not original source


void FUN_00003740(ushort param_1)

{
  ushort uVar1;
  undefined4 uVar2;
  char *pcVar3;
  longlong lVar4;
  
  FUN_000083cc(0xfffff137,0);
  for (pcVar3 = FUN_000043a0(0); pcVar3 != (char *)0x0; pcVar3 = FUN_000043a0((longlong)pcVar3)) {
    if ((((*(ushort *)(pcVar3 + 8) & param_1) != 0) && ((*(ushort *)(pcVar3 + 8) & 0xec8) != 0)) &&
       ((uVar1 = FUN_00005474((longlong)pcVar3), (uVar1 & 4) != 0 || ((uVar1 & 8) != 0)))) {
      FUN_000083cc(~(uint)*(ushort *)(pcVar3 + 8),(uint)*(ushort *)(pcVar3 + 8));
    }
  }
  lVar4 = FUN_00007d44(4);
  if (*(byte *)(lVar4 + 2) < 3) {
    uVar1 = 0;
  }
  else {
    uVar2 = FUN_000075c0(0);
    uVar1 = (ushort)uVar2 & 0xfff;
  }
  if (uVar1 == 0) {
    uVar1 = FUN_00003830();
  }
  pcVar3 = (char *)0x0;
  while (pcVar3 = FUN_000043a0((longlong)pcVar3), pcVar3 != (char *)0x0) {
    if ((*(ushort *)(pcVar3 + 8) & uVar1) != 0) {
      FUN_00005714((longlong)pcVar3);
      lVar4 = FUN_00007d44(0x1b);
      if ((3 < *(byte *)(lVar4 + 2)) && ((*(byte *)(lVar4 + 4) & 2) != 0)) {
        FUN_000083cc(~(uint)*(ushort *)(pcVar3 + 8),(uint)*(ushort *)(pcVar3 + 8));
      }
    }
  }
  FUN_00003830();
  return;
}

