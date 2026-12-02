// rea decompile_all
// name: FUN_00007bb0
// address: 0x7bb0
// body: available
// range: 0x7bb0-0x7c5d inclusive
// non_contiguous: false
// provider: Ghidra 12.2 (ghidra)
// analysis_profile: b722ba9b533187cab24b8570d037a38800b27dcb998dd0477927ae67009e267f
// limitations: The session serves operations only after Ghidra reports default auto-analysis complete; incomplete analysis does not expose partial results.; Ghidra Program checkpoint mode is disabled: closing discards metadata edits; original executable bytes are unchanged. For stock ELF/PE/Mach-O on Linux/macOS, set REA_GHIDRA_CHECKPOINT_DIR to a private absolute directory before starting REA (restart MCP after changing its startup environment).; Cancelling an active Ghidra request terminates its ephemeral database and discards session annotations. The selected target remains open; the next provider query imports the original artifact again.; Default-space addresses use lowercase 0x-prefixed hexadecimal; other address spaces use <percent-encoded-space>:0x<hex>.; This session uses Ghidra 12.2. The bridge is verified against 12.1.4; other 12.x (>=12.1) builds are accepted and the observed version is reported.; Pseudocode is Ghidra decompiler output, not original source and not text-equivalent to Hopper output.; External functions and functions without an analyzable body return null; other decompiler failures remain explicit.
// pseudocode: provider-specific; not original source


ushort FUN_00007bb0(ushort param_1,longlong param_2,ushort param_3)

{
  longlong lVar1;
  ushort uVar2;
  ushort uVar3;
  ushort uVar4;
  
  uVar4 = *(ushort *)(param_2 + 0x18 + (ulonglong)(ushort)((param_1 >> 8 & 7) - 1) * 0x10);
  uVar2 = uVar4 & 0xff;
  if ((uVar2 == 2) || (uVar2 == 4)) {
    if ((param_3 & 0x700) == 0x100) {
      uVar3 = param_3 & 0xfaff | 0x200;
    }
    else {
      uVar3 = param_3 & 63999 | 0x100;
    }
    lVar1 = FUN_00007748(uVar3);
    if (lVar1 == 0) {
      if (uVar2 == 2) {
        uVar4 = uVar4 & 0xff01 | 1;
      }
      else if (uVar2 == 4) {
        uVar4 = uVar4 & 0xff03 | 3;
      }
    }
  }
  return uVar4;
}

