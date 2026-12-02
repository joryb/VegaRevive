// rea decompile_all
// name: FUN_00007444
// address: 0x7444
// body: available
// range: 0x7444-0x74f1 inclusive
// non_contiguous: false
// provider: Ghidra 12.2 (ghidra)
// analysis_profile: b722ba9b533187cab24b8570d037a38800b27dcb998dd0477927ae67009e267f
// limitations: The session serves operations only after Ghidra reports default auto-analysis complete; incomplete analysis does not expose partial results.; Ghidra Program checkpoint mode is disabled: closing discards metadata edits; original executable bytes are unchanged. For stock ELF/PE/Mach-O on Linux/macOS, set REA_GHIDRA_CHECKPOINT_DIR to a private absolute directory before starting REA (restart MCP after changing its startup environment).; Cancelling an active Ghidra request terminates its ephemeral database and discards session annotations. The selected target remains open; the next provider query imports the original artifact again.; Default-space addresses use lowercase 0x-prefixed hexadecimal; other address spaces use <percent-encoded-space>:0x<hex>.; This session uses Ghidra 12.2. The bridge is verified against 12.1.4; other 12.x (>=12.1) builds are accepted and the observed version is reported.; Pseudocode is Ghidra decompiler output, not original source and not text-equivalent to Hopper output.; External functions and functions without an analyzable body return null; other decompiler failures remain explicit.
// pseudocode: provider-specific; not original source


void FUN_00007444(void)

{
  ushort uVar1;
  char *pcVar2;
  longlong lVar3;
  short *psVar4;
  ushort uVar5;
  
  pcVar2 = FUN_00004298(2);
  uVar5 = 0;
  if (pcVar2 != (char *)0x0) {
    FUN_00009730('\a',(longlong)pcVar2);
    uVar1 = FUN_00005474((longlong)pcVar2);
    if ((uVar1 & 4) == 0) {
      lVar3 = FUN_00007d44(6);
      if (lVar3 == 0) {
        psVar4 = (short *)0x0;
      }
      else {
        psVar4 = (short *)(lVar3 + 4);
      }
      if (*psVar4 == 0) {
        FUN_000083cc(0xfffffffd,0);
        uVar1 = 0x16;
        lVar3 = FUN_00007d44(0x16);
        if (3 < *(byte *)(lVar3 + 3)) {
          uVar5 = *(ushort *)(lVar3 + 4);
        }
        lVar3 = FUN_00007d44(uVar1);
        if (*(byte *)(lVar3 + 3) < 4) {
          return;
        }
        *(ushort *)(lVar3 + 4) = uVar5 & 0xfffd;
        return;
      }
    }
    FUN_000083cc(0xfffffffd,2);
    FUN_000059a0((longlong)pcVar2);
  }
  return;
}

