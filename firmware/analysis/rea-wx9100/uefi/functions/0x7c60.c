// rea decompile_all
// name: FUN_00007c60
// address: 0x7c60
// body: available
// range: 0x7c60-0x7d42 inclusive
// non_contiguous: false
// provider: Ghidra 12.2 (ghidra)
// analysis_profile: b722ba9b533187cab24b8570d037a38800b27dcb998dd0477927ae67009e267f
// limitations: The session serves operations only after Ghidra reports default auto-analysis complete; incomplete analysis does not expose partial results.; Ghidra Program checkpoint mode is disabled: closing discards metadata edits; original executable bytes are unchanged. For stock ELF/PE/Mach-O on Linux/macOS, set REA_GHIDRA_CHECKPOINT_DIR to a private absolute directory before starting REA (restart MCP after changing its startup environment).; Cancelling an active Ghidra request terminates its ephemeral database and discards session annotations. The selected target remains open; the next provider query imports the original artifact again.; Default-space addresses use lowercase 0x-prefixed hexadecimal; other address spaces use <percent-encoded-space>:0x<hex>.; This session uses Ghidra 12.2. The bridge is verified against 12.1.4; other 12.x (>=12.1) builds are accepted and the observed version is reported.; Pseudocode is Ghidra decompiler output, not original source and not text-equivalent to Hopper output.; External functions and functions without an analyzable body return null; other decompiler failures remain explicit.
// pseudocode: provider-specific; not original source


void FUN_00007c60(ushort param_1,longlong param_2,ushort param_3)

{
  char cVar1;
  char *pcVar2;
  char *pcVar3;
  longlong lVar4;
  char *pcVar5;
  ulonglong uVar6;
  
  pcVar2 = FUN_00007704(param_3,'\x01');
  pcVar5 = (char *)0x0;
  if (pcVar2 != (char *)0x0) {
    uVar6 = (ulonglong)(ushort)((param_1 >> 8 & 7) - 1);
    if (*(char *)(param_2 + 0x1a + uVar6 * 0x10) == -1) {
      cVar1 = '\0';
    }
    else {
      lVar4 = FUN_00007794(0x7103);
      if (lVar4 == 0) {
        pcVar3 = (char *)0x0;
      }
      else {
        pcVar3 = FUN_00007704(*(ushort *)(lVar4 + 2),'\x11');
      }
      cVar1 = pcVar3[(ulonglong)*(byte *)(param_2 + 0x1a + uVar6 * 0x10) + 2];
    }
    pcVar2[2] = cVar1;
    pcVar2 = FUN_00007704(param_3,'\x02');
    if (pcVar2 != (char *)0x0) {
      if (*(char *)(param_2 + 0x1b + uVar6 * 0x10) != -1) {
        lVar4 = FUN_00007794(0x7103);
        if (lVar4 != 0) {
          pcVar5 = FUN_00007704(*(ushort *)(lVar4 + 2),'\x10');
        }
        pcVar5 = (char *)(ulonglong)
                         (byte)pcVar5[(ulonglong)*(byte *)(param_2 + 0x1b + uVar6 * 0x10) + 2];
      }
      pcVar2[2] = (char)pcVar5;
    }
  }
  return;
}

