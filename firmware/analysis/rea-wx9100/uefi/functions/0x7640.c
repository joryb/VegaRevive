// rea decompile_all
// name: FUN_00007640
// address: 0x7640
// body: available
// range: 0x7640-0x7702 inclusive
// non_contiguous: false
// provider: Ghidra 12.2 (ghidra)
// analysis_profile: b722ba9b533187cab24b8570d037a38800b27dcb998dd0477927ae67009e267f
// limitations: The session serves operations only after Ghidra reports default auto-analysis complete; incomplete analysis does not expose partial results.; Ghidra Program checkpoint mode is disabled: closing discards metadata edits; original executable bytes are unchanged. For stock ELF/PE/Mach-O on Linux/macOS, set REA_GHIDRA_CHECKPOINT_DIR to a private absolute directory before starting REA (restart MCP after changing its startup environment).; Cancelling an active Ghidra request terminates its ephemeral database and discards session annotations. The selected target remains open; the next provider query imports the original artifact again.; Default-space addresses use lowercase 0x-prefixed hexadecimal; other address spaces use <percent-encoded-space>:0x<hex>.; This session uses Ghidra 12.2. The bridge is verified against 12.1.4; other 12.x (>=12.1) builds are accepted and the observed version is reported.; Pseudocode is Ghidra decompiler output, not original source and not text-equivalent to Hopper output.; External functions and functions without an analyzable body return null; other decompiler failures remain explicit.
// pseudocode: provider-specific; not original source


undefined8 FUN_00007640(short param_1)

{
  int iVar1;
  short sVar2;
  longlong lVar3;
  short local_26 [19];
  
  sVar2 = 2;
  local_26[0] = 0x2400;
  local_26[1] = 8;
  local_26[2] = 0x2800;
  local_26[3] = 0x80;
  local_26[4] = 0x3800;
  local_26[5] = 0x200;
  local_26[6] = 0x4000;
  local_26[7] = 0x400;
  local_26[8] = 0x4400;
  local_26[9] = 0x800;
  local_26[10] = 0x4800;
  local_26[0xb] = 0x40;
  local_26[0xc] = 0x3400;
  local_26[0xd] = 0;
  local_26[0xe] = 0;
  iVar1 = 0;
  lVar3 = 0;
  do {
    if (sVar2 == param_1) {
      return CONCAT62((int6)(short)((uint)iVar1 >> 0x10),local_26[(longlong)iVar1 * 2]);
    }
    sVar2 = local_26[lVar3 * 2 + 1];
    lVar3 = lVar3 + 1;
    iVar1 = iVar1 + 1;
  } while (sVar2 != 0);
  return 0;
}

