// rea decompile_all
// name: FUN_00003658
// address: 0x3658
// body: available
// range: 0x3658-0x373d inclusive
// non_contiguous: false
// provider: Ghidra 12.2 (ghidra)
// analysis_profile: b722ba9b533187cab24b8570d037a38800b27dcb998dd0477927ae67009e267f
// limitations: The session serves operations only after Ghidra reports default auto-analysis complete; incomplete analysis does not expose partial results.; Ghidra Program checkpoint mode is disabled: closing discards metadata edits; original executable bytes are unchanged. For stock ELF/PE/Mach-O on Linux/macOS, set REA_GHIDRA_CHECKPOINT_DIR to a private absolute directory before starting REA (restart MCP after changing its startup environment).; Cancelling an active Ghidra request terminates its ephemeral database and discards session annotations. The selected target remains open; the next provider query imports the original artifact again.; Default-space addresses use lowercase 0x-prefixed hexadecimal; other address spaces use <percent-encoded-space>:0x<hex>.; This session uses Ghidra 12.2. The bridge is verified against 12.1.4; other 12.x (>=12.1) builds are accepted and the observed version is reported.; Pseudocode is Ghidra decompiler output, not original source and not text-equivalent to Hopper output.; External functions and functions without an analyzable body return null; other decompiler failures remain explicit.
// pseudocode: provider-specific; not original source


void FUN_00003658(uint *param_1)

{
  ushort uVar1;
  bool bVar2;
  byte bVar3;
  longlong lVar4;
  ushort local_28 [20];
  
  local_28[0] = 0x300;
  local_28[1] = 8;
  local_28[0xe] = 0;
  local_28[2] = 0x301;
  local_28[7] = 0x400;
  local_28[3] = 0x80;
  local_28[0xc] = 0x400;
  local_28[4] = 0x302;
  local_28[0xf] = 0;
  local_28[5] = 0x200;
  bVar2 = true;
  local_28[6] = 0x303;
  local_28[8] = 0x304;
  local_28[9] = 0x800;
  local_28[10] = 0x305;
  local_28[0xb] = 0x40;
  lVar4 = 6;
  local_28[0xd] = 2;
  do {
    if (bVar2) {
      bVar3 = 0;
      do {
        if (local_28[(ulonglong)bVar3 * 2] == (ushort)*param_1) break;
        bVar3 = bVar3 + 1;
      } while (bVar3 < 7);
      uVar1 = local_28[(ulonglong)bVar3 * 2 + 1];
      *param_1 = (uint)uVar1;
      if (uVar1 == 0) {
        bVar2 = false;
      }
    }
    else {
      *param_1 = 0;
    }
    param_1 = param_1 + 1;
    lVar4 = lVar4 + -1;
    if (lVar4 == 0) {
      return;
    }
  } while( true );
}

