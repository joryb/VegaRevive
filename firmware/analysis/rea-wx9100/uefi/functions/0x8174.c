// rea decompile_all
// name: FUN_00008174
// address: 0x8174
// body: available
// range: 0x8174-0x8287 inclusive
// non_contiguous: false
// provider: Ghidra 12.2 (ghidra)
// analysis_profile: b722ba9b533187cab24b8570d037a38800b27dcb998dd0477927ae67009e267f
// limitations: The session serves operations only after Ghidra reports default auto-analysis complete; incomplete analysis does not expose partial results.; Ghidra Program checkpoint mode is disabled: closing discards metadata edits; original executable bytes are unchanged. For stock ELF/PE/Mach-O on Linux/macOS, set REA_GHIDRA_CHECKPOINT_DIR to a private absolute directory before starting REA (restart MCP after changing its startup environment).; Cancelling an active Ghidra request terminates its ephemeral database and discards session annotations. The selected target remains open; the next provider query imports the original artifact again.; Default-space addresses use lowercase 0x-prefixed hexadecimal; other address spaces use <percent-encoded-space>:0x<hex>.; This session uses Ghidra 12.2. The bridge is verified against 12.1.4; other 12.x (>=12.1) builds are accepted and the observed version is reported.; Pseudocode is Ghidra decompiler output, not original source and not text-equivalent to Hopper output.; External functions and functions without an analyzable body return null; other decompiler failures remain explicit.
// pseudocode: provider-specific; not original source


void FUN_00008174(int param_1)

{
  uint uVar1;
  int iVar2;
  uint uVar3;
  longlong lVar4;
  uint uVar5;
  uint local_res10 [2];
  uint local_res18 [2];
  
  lVar4 = FUN_00007d44(0xe);
  if (((lVar4 != 0) &&
      (((*(byte *)(lVar4 + 2) != 2 || (1 < *(byte *)(lVar4 + 3))) && (1 < *(byte *)(lVar4 + 2)))))
     && (uVar1 = *(uint *)(lVar4 + 0x24), uVar1 != 0)) {
    if (((lVar4 == 0) || ((*(byte *)(lVar4 + 2) == 2 && (*(byte *)(lVar4 + 3) < 2)))) ||
       (*(byte *)(lVar4 + 2) < 2)) {
      uVar5 = 100;
    }
    else {
      uVar5 = *(uint *)(lVar4 + 0x28) / 100;
    }
    uVar5 = uVar5 * param_1;
    FUN_00006dbc(*(longlong *)(DAT_0000e7e8 + 0x50),uVar1,local_res10);
    uVar3 = local_res10[0];
    iVar2 = -local_res10[0];
    if (uVar5 < iVar2 - 1U) {
      do {
        FUN_00006dbc(*(longlong *)(DAT_0000e7e8 + 0x50),uVar1,local_res18);
      } while (local_res18[0] < uVar5 + local_res10[0]);
    }
    else {
      do {
        FUN_00006dbc(*(longlong *)(DAT_0000e7e8 + 0x50),uVar1,local_res18);
      } while (uVar3 <= local_res18[0]);
      do {
        FUN_00006dbc(*(longlong *)(DAT_0000e7e8 + 0x50),uVar1,local_res10);
      } while (local_res10[0] < uVar5 - (iVar2 - 1U));
    }
  }
  return;
}

