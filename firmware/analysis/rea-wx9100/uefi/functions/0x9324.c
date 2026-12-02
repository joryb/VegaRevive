// rea decompile_all
// name: FUN_00009324
// address: 0x9324
// body: available
// range: 0x9324-0x93d6 inclusive
// non_contiguous: false
// provider: Ghidra 12.2 (ghidra)
// analysis_profile: b722ba9b533187cab24b8570d037a38800b27dcb998dd0477927ae67009e267f
// limitations: The session serves operations only after Ghidra reports default auto-analysis complete; incomplete analysis does not expose partial results.; Ghidra Program checkpoint mode is disabled: closing discards metadata edits; original executable bytes are unchanged. For stock ELF/PE/Mach-O on Linux/macOS, set REA_GHIDRA_CHECKPOINT_DIR to a private absolute directory before starting REA (restart MCP after changing its startup environment).; Cancelling an active Ghidra request terminates its ephemeral database and discards session annotations. The selected target remains open; the next provider query imports the original artifact again.; Default-space addresses use lowercase 0x-prefixed hexadecimal; other address spaces use <percent-encoded-space>:0x<hex>.; This session uses Ghidra 12.2. The bridge is verified against 12.1.4; other 12.x (>=12.1) builds are accepted and the observed version is reported.; Pseudocode is Ghidra decompiler output, not original source and not text-equivalent to Hopper output.; External functions and functions without an analyzable body return null; other decompiler failures remain explicit.
// pseudocode: provider-specific; not original source


void FUN_00009324(undefined4 *param_1,undefined8 param_2,undefined8 param_3,ushort *param_4)

{
  ushort uVar1;
  uint uVar2;
  ulonglong uVar3;
  uint uVar4;
  uint uVar5;
  
  uVar4 = 0;
  *param_1 = 0;
  param_1[1] = (uint)*param_4;
  uVar5 = 1;
  param_1[2] = (uint)param_4[1];
  uVar1 = param_4[2];
  param_1[3] = 1;
  param_1[8] = (uint)uVar1;
  uVar2 = 0;
  if ((char)param_4[6] != '\0') {
    uVar3 = (ulonglong)(byte)param_4[6];
    do {
      uVar2 = uVar2 | uVar5;
      uVar5 = uVar5 * 2;
      uVar3 = uVar3 - 1;
    } while (uVar3 != 0);
  }
  uVar5 = 1;
  param_1[4] = uVar2 << (*(byte *)((longlong)param_4 + 0xd) & 0x1f);
  uVar2 = 0;
  if ((char)param_4[7] != '\0') {
    uVar3 = (ulonglong)(byte)param_4[7];
    do {
      uVar2 = uVar2 | uVar5;
      uVar5 = uVar5 * 2;
      uVar3 = uVar3 - 1;
    } while (uVar3 != 0);
  }
  uVar5 = 1;
  param_1[5] = uVar2 << (*(byte *)((longlong)param_4 + 0xf) & 0x1f);
  uVar2 = 0;
  if ((char)param_4[8] != '\0') {
    uVar3 = (ulonglong)(byte)param_4[8];
    do {
      uVar2 = uVar2 | uVar5;
      uVar5 = uVar5 * 2;
      uVar3 = uVar3 - 1;
    } while (uVar3 != 0);
  }
  param_1[6] = uVar2 << (*(byte *)((longlong)param_4 + 0x11) & 0x1f);
  uVar5 = 1;
  if ((char)param_4[9] != '\0') {
    uVar3 = (ulonglong)(byte)param_4[9];
    do {
      uVar4 = uVar4 | uVar5;
      uVar5 = uVar5 * 2;
      uVar3 = uVar3 - 1;
    } while (uVar3 != 0);
  }
  param_1[7] = uVar4 << (*(byte *)((longlong)param_4 + 0x13) & 0x1f);
  return;
}

