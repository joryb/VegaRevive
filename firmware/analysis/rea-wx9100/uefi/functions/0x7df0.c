// rea decompile_all
// name: FUN_00007df0
// address: 0x7df0
// body: available
// range: 0x7df0-0x7eed inclusive
// non_contiguous: false
// provider: Ghidra 12.2 (ghidra)
// analysis_profile: b722ba9b533187cab24b8570d037a38800b27dcb998dd0477927ae67009e267f
// limitations: The session serves operations only after Ghidra reports default auto-analysis complete; incomplete analysis does not expose partial results.; Ghidra Program checkpoint mode is disabled: closing discards metadata edits; original executable bytes are unchanged. For stock ELF/PE/Mach-O on Linux/macOS, set REA_GHIDRA_CHECKPOINT_DIR to a private absolute directory before starting REA (restart MCP after changing its startup environment).; Cancelling an active Ghidra request terminates its ephemeral database and discards session annotations. The selected target remains open; the next provider query imports the original artifact again.; Default-space addresses use lowercase 0x-prefixed hexadecimal; other address spaces use <percent-encoded-space>:0x<hex>.; This session uses Ghidra 12.2. The bridge is verified against 12.1.4; other 12.x (>=12.1) builds are accepted and the observed version is reported.; Pseudocode is Ghidra decompiler output, not original source and not text-equivalent to Hopper output.; External functions and functions without an analyzable body return null; other decompiler failures remain explicit.
// pseudocode: provider-specific; not original source


void FUN_00007df0(ushort param_1,uint *param_2,ushort param_3)

{
  ushort uVar1;
  uint uVar2;
  ushort uVar3;
  ushort uVar4;
  ulonglong uVar5;
  ushort uVar6;
  uint *puVar7;
  
  uVar1 = param_3 >> 2;
  uVar3 = uVar1 * 4;
  uVar4 = 0;
  if ((3 < param_3) && (uVar4 = 0, uVar1 != 0)) {
    uVar5 = (ulonglong)uVar1;
    puVar7 = param_2;
    uVar6 = param_1;
    do {
      uVar2 = FUN_0000a350(uVar6);
      uVar6 = uVar6 + 4;
      *puVar7 = uVar2;
      puVar7 = puVar7 + 1;
      uVar5 = uVar5 - 1;
      uVar4 = uVar1;
    } while (uVar5 != 0);
  }
  if (uVar3 < param_3) {
    uVar2 = FUN_0000a350(param_1 + uVar4 * 4);
    *(char *)((ulonglong)uVar3 + (longlong)param_2) = (char)uVar2;
    if ((ushort)(uVar3 + 1) < param_3) {
      *(char *)((ulonglong)(ushort)(uVar3 + 1) + (longlong)param_2) = (char)(uVar2 >> 8);
      if ((ushort)(uVar3 + 2) < param_3) {
        *(char *)((ulonglong)(ushort)(uVar3 + 2) + (longlong)param_2) = (char)(uVar2 >> 0x10);
        if ((ushort)(uVar3 + 3) < param_3) {
          *(char *)((ulonglong)(ushort)(uVar3 + 3) + (longlong)param_2) = (char)(uVar2 >> 0x18);
        }
      }
    }
  }
  return;
}

