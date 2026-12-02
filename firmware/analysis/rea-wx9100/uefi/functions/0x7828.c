// rea decompile_all
// name: FUN_00007828
// address: 0x7828
// body: available
// range: 0x7828-0x7943 inclusive
// non_contiguous: false
// provider: Ghidra 12.2 (ghidra)
// analysis_profile: b722ba9b533187cab24b8570d037a38800b27dcb998dd0477927ae67009e267f
// limitations: The session serves operations only after Ghidra reports default auto-analysis complete; incomplete analysis does not expose partial results.; Ghidra Program checkpoint mode is disabled: closing discards metadata edits; original executable bytes are unchanged. For stock ELF/PE/Mach-O on Linux/macOS, set REA_GHIDRA_CHECKPOINT_DIR to a private absolute directory before starting REA (restart MCP after changing its startup environment).; Cancelling an active Ghidra request terminates its ephemeral database and discards session annotations. The selected target remains open; the next provider query imports the original artifact again.; Default-space addresses use lowercase 0x-prefixed hexadecimal; other address spaces use <percent-encoded-space>:0x<hex>.; This session uses Ghidra 12.2. The bridge is verified against 12.1.4; other 12.x (>=12.1) builds are accepted and the observed version is reported.; Pseudocode is Ghidra decompiler output, not original source and not text-equivalent to Hopper output.; External functions and functions without an analyzable body return null; other decompiler failures remain explicit.
// pseudocode: provider-specific; not original source


void FUN_00007828(void)

{
  char cVar1;
  longlong lVar2;
  char *pcVar3;
  undefined7 in_stack_ffffffffffffff51;
  undefined1 local_98 [144];
  
  local_98._0_2_ = 0;
  FUN_0000e760((undefined4 *)(local_98 + 2),0,0x8a);
  lVar2 = FUN_00007794(0x7103);
  if (lVar2 != 0) {
    lVar2 = FUN_00007d44(0x1e);
    if (lVar2 != 0) {
      FUN_00007944(lVar2 + 0x38);
    }
    lVar2 = FUN_00007794(0x7103);
    if (lVar2 == 0) {
      pcVar3 = (char *)0x0;
    }
    else {
      pcVar3 = FUN_00007704(*(ushort *)(lVar2 + 2),'\x01');
    }
    if (pcVar3 != (char *)0x0) {
      cVar1 = FUN_0000bb94(pcVar3[2],pcVar3[3],1,2,0,CONCAT71(in_stack_ffffffffffffff51,0x32),0x3000
                          );
      if (cVar1 == '\x01') {
        cVar1 = FUN_0000bb94(pcVar3[2],pcVar3[3],0x8c,2,0,CONCAT71(in_stack_ffffffffffffff51,0x32),
                             0x3000);
        if (cVar1 == '\x01') {
          FUN_00007df0(0x3000,(uint *)local_98,0x8c);
        }
        FUN_00007944((longlong)local_98);
      }
      else {
        FUN_00007944((longlong)local_98);
        lVar2 = FUN_00007d44(0x16);
        if (3 < *(byte *)(lVar2 + 3)) {
          *(undefined2 *)(lVar2 + 4) = 0;
        }
      }
    }
  }
  return;
}

