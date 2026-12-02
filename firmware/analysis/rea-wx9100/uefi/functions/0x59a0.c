// rea decompile_all
// name: FUN_000059a0
// address: 0x59a0
// body: available
// range: 0x59a0-0x5a7b inclusive
// non_contiguous: false
// provider: Ghidra 12.2 (ghidra)
// analysis_profile: b722ba9b533187cab24b8570d037a38800b27dcb998dd0477927ae67009e267f
// limitations: The session serves operations only after Ghidra reports default auto-analysis complete; incomplete analysis does not expose partial results.; Ghidra Program checkpoint mode is disabled: closing discards metadata edits; original executable bytes are unchanged. For stock ELF/PE/Mach-O on Linux/macOS, set REA_GHIDRA_CHECKPOINT_DIR to a private absolute directory before starting REA (restart MCP after changing its startup environment).; Cancelling an active Ghidra request terminates its ephemeral database and discards session annotations. The selected target remains open; the next provider query imports the original artifact again.; Default-space addresses use lowercase 0x-prefixed hexadecimal; other address spaces use <percent-encoded-space>:0x<hex>.; Ghidra Listing reports a terminal call at 0x5a77 to 0x5714 FUN_00005714 (external=false, thunk=false, hasNoReturn=false); fallthrough is excluded by Ghidra's flow model. The reason for the terminal flow is not established by this observation.; This session uses Ghidra 12.2. The bridge is verified against 12.1.4; other 12.x (>=12.1) builds are accepted and the observed version is reported.; Pseudocode is Ghidra decompiler output, not original source and not text-equivalent to Hopper output.; External functions and functions without an analyzable body return null; other decompiler failures remain explicit.
// pseudocode: provider-specific; not original source


void FUN_000059a0(longlong param_1)

{
  longlong lVar1;
  undefined4 *puVar2;
  longlong lVar3;
  longlong lVar4;
  char cVar5;
  
  FUN_0000e760((undefined4 *)(param_1 + 0x14c),0,0x184);
  if ((*(byte *)(param_1 + 0x148) & 4) != 0) {
    FUN_00005b30(param_1 + 0x28,param_1);
    lVar1 = FUN_00007d44(6);
    if (lVar1 == 0) {
      puVar2 = (undefined4 *)0x0;
    }
    else {
      puVar2 = (undefined4 *)(lVar1 + 4);
    }
    lVar4 = (param_1 + 0x168) - (longlong)puVar2;
    lVar1 = 7;
    do {
      lVar3 = lVar1;
      *puVar2 = *(undefined4 *)(lVar4 + (longlong)puVar2);
      puVar2 = puVar2 + 1;
      lVar1 = lVar3 + -1;
    } while (lVar1 != 0);
    cVar5 = *(char *)(param_1 + 0x2b5);
    lVar1 = FUN_00007d44((short)lVar3 + 5);
    if ((((lVar1 != 0) && (*(char *)(lVar1 + 2) != '\x01')) && (cVar5 != '\0')) &&
       (*(char *)(lVar1 + 0x33) = cVar5, cVar5 == '\x02')) {
      *(ushort *)(lVar1 + 0x24) = *(ushort *)(lVar1 + 0x24) | 2;
    }
  }
  lVar1 = FUN_00007d44(6);
  if ((lVar1 != 0) && (*(char *)(lVar1 + 2) != '\x01')) {
    *(undefined1 *)(lVar1 + 0x34) = *(undefined1 *)(param_1 + 0x131);
    *(undefined1 *)(lVar1 + 0x36) = *(undefined1 *)(param_1 + 0x12a);
    *(undefined1 *)(lVar1 + 0x35) = *(undefined1 *)(param_1 + 0x129);
    *(undefined1 *)(lVar1 + 0x37) = *(undefined1 *)(param_1 + 299);
  }
  FUN_00005714(param_1);
  return;
}

