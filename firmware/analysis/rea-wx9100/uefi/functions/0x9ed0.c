// rea decompile_all
// name: FUN_00009ed0
// address: 0x9ed0
// body: available
// range: 0x9ed0-0x9f62 inclusive
// non_contiguous: false
// provider: Ghidra 12.2 (ghidra)
// analysis_profile: b722ba9b533187cab24b8570d037a38800b27dcb998dd0477927ae67009e267f
// limitations: The session serves operations only after Ghidra reports default auto-analysis complete; incomplete analysis does not expose partial results.; Ghidra Program checkpoint mode is disabled: closing discards metadata edits; original executable bytes are unchanged. For stock ELF/PE/Mach-O on Linux/macOS, set REA_GHIDRA_CHECKPOINT_DIR to a private absolute directory before starting REA (restart MCP after changing its startup environment).; Cancelling an active Ghidra request terminates its ephemeral database and discards session annotations. The selected target remains open; the next provider query imports the original artifact again.; Default-space addresses use lowercase 0x-prefixed hexadecimal; other address spaces use <percent-encoded-space>:0x<hex>.; This session uses Ghidra 12.2. The bridge is verified against 12.1.4; other 12.x (>=12.1) builds are accepted and the observed version is reported.; Pseudocode is Ghidra decompiler output, not original source and not text-equivalent to Hopper output.; External functions and functions without an analyzable body return null; other decompiler failures remain explicit.
// pseudocode: provider-specific; not original source


void FUN_00009ed0(ushort param_1,ushort param_2)

{
  uint uVar1;
  longlong lVar2;
  ushort *puVar3;
  uint uVar4;
  
  lVar2 = *(longlong *)(DAT_0000e7e8 + 0x58);
  uVar1 = *(uint *)(lVar2 + 0x2f30);
  if (uVar1 < 0x18) {
    puVar3 = FUN_00009bd8(param_1,param_2,'\0');
    uVar4 = 0;
    if (puVar3 == (ushort *)0x0) {
      if (*(uint *)(lVar2 + 0x2f30) != 0) {
        puVar3 = (ushort *)(lVar2 + 0x2f36);
        do {
          if ((puVar3[-1] == param_1) && (*puVar3 == param_2)) {
            return;
          }
          uVar4 = uVar4 + 1;
          puVar3 = puVar3 + 4;
        } while (uVar4 < *(uint *)(lVar2 + 0x2f30));
      }
      *(ushort *)(lVar2 + 0x2f34 + (ulonglong)uVar1 * 8) = param_1;
      *(ushort *)(lVar2 + 0x2f36 + (ulonglong)uVar1 * 8) = param_2;
      *(int *)(lVar2 + 0x2f30) = *(int *)(lVar2 + 0x2f30) + 1;
    }
  }
  return;
}

