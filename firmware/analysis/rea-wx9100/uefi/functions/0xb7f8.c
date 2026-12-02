// rea decompile_all
// name: FUN_0000b7f8
// address: 0xb7f8
// body: available
// range: 0xb7f8-0xb87c inclusive
// non_contiguous: false
// provider: Ghidra 12.2 (ghidra)
// analysis_profile: b722ba9b533187cab24b8570d037a38800b27dcb998dd0477927ae67009e267f
// limitations: The session serves operations only after Ghidra reports default auto-analysis complete; incomplete analysis does not expose partial results.; Ghidra Program checkpoint mode is disabled: closing discards metadata edits; original executable bytes are unchanged. For stock ELF/PE/Mach-O on Linux/macOS, set REA_GHIDRA_CHECKPOINT_DIR to a private absolute directory before starting REA (restart MCP after changing its startup environment).; Cancelling an active Ghidra request terminates its ephemeral database and discards session annotations. The selected target remains open; the next provider query imports the original artifact again.; Default-space addresses use lowercase 0x-prefixed hexadecimal; other address spaces use <percent-encoded-space>:0x<hex>.; This session uses Ghidra 12.2. The bridge is verified against 12.1.4; other 12.x (>=12.1) builds are accepted and the observed version is reported.; Pseudocode is Ghidra decompiler output, not original source and not text-equivalent to Hopper output.; External functions and functions without an analyzable body return null; other decompiler failures remain explicit.
// pseudocode: provider-specific; not original source


undefined8 FUN_0000b7f8(longlong param_1)

{
  char cVar1;
  undefined8 uVar2;
  undefined7 extraout_var;
  undefined7 extraout_var_00;
  undefined7 uVar3;
  ushort uVar4;
  undefined1 local_res8 [8];
  
  local_res8[0] = 0;
  uVar2 = FUN_00007640(*(short *)(param_1 + 8));
  uVar4 = (short)uVar2 + 0x128;
  cVar1 = FUN_0000bbe8(*(undefined1 *)(param_1 + 0x10),*(char *)(param_1 + 0x11),0x47900000,0,uVar4,
                       local_res8,10);
  uVar3 = extraout_var;
  if (cVar1 == '\0') {
    FUN_00007df0(uVar4,(uint *)(param_1 + 0x128),8);
    uVar3 = extraout_var_00;
  }
  return CONCAT71(uVar3,cVar1);
}

