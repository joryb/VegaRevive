// rea decompile_all
// name: FUN_000098e0
// address: 0x98e0
// body: available
// range: 0x98e0-0x99c0 inclusive
// non_contiguous: false
// provider: Ghidra 12.2 (ghidra)
// analysis_profile: b722ba9b533187cab24b8570d037a38800b27dcb998dd0477927ae67009e267f
// limitations: The session serves operations only after Ghidra reports default auto-analysis complete; incomplete analysis does not expose partial results.; Ghidra Program checkpoint mode is disabled: closing discards metadata edits; original executable bytes are unchanged. For stock ELF/PE/Mach-O on Linux/macOS, set REA_GHIDRA_CHECKPOINT_DIR to a private absolute directory before starting REA (restart MCP after changing its startup environment).; Cancelling an active Ghidra request terminates its ephemeral database and discards session annotations. The selected target remains open; the next provider query imports the original artifact again.; Default-space addresses use lowercase 0x-prefixed hexadecimal; other address spaces use <percent-encoded-space>:0x<hex>.; This session uses Ghidra 12.2. The bridge is verified against 12.1.4; other 12.x (>=12.1) builds are accepted and the observed version is reported.; Pseudocode is Ghidra decompiler output, not original source and not text-equivalent to Hopper output.; External functions and functions without an analyzable body return null; other decompiler failures remain explicit.
// pseudocode: provider-specific; not original source


void FUN_000098e0(char param_1,longlong param_2)

{
  undefined1 uVar1;
  char cVar2;
  char cVar3;
  undefined8 uVar4;
  ushort uVar5;
  undefined1 local_res10 [8];
  
  uVar1 = *(undefined1 *)(param_2 + 0x10);
  cVar2 = *(char *)(param_2 + 0x11);
  local_res10[0] = 0;
  uVar4 = FUN_00007640(*(short *)(param_2 + 8));
  uVar5 = (short)uVar4 + 0x3e0;
  cVar3 = FUN_0000bbe8(uVar1,cVar2,0x4090010a,0,uVar5,local_res10,10);
  if (cVar3 == '\0') {
    FUN_00007df0(uVar5,(uint *)(param_2 + 0x3bf),1);
    if (param_1 == '\0') {
      *(byte *)(param_2 + 0x3bf) = *(byte *)(param_2 + 0x3bf) & 0x7f;
    }
    else {
      *(byte *)(param_2 + 0x3bf) = *(byte *)(param_2 + 0x3bf) | 0x80;
    }
    FUN_0000bbe8(uVar1,cVar2,0x5080010a,param_2 + 0x3bf,0,local_res10,10);
  }
  return;
}

