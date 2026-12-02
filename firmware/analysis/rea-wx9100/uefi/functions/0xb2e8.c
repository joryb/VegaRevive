// rea decompile_all
// name: FUN_0000b2e8
// address: 0xb2e8
// body: available
// range: 0xb2e8-0xb4e6 inclusive
// non_contiguous: false
// provider: Ghidra 12.2 (ghidra)
// analysis_profile: b722ba9b533187cab24b8570d037a38800b27dcb998dd0477927ae67009e267f
// limitations: The session serves operations only after Ghidra reports default auto-analysis complete; incomplete analysis does not expose partial results.; Ghidra Program checkpoint mode is disabled: closing discards metadata edits; original executable bytes are unchanged. For stock ELF/PE/Mach-O on Linux/macOS, set REA_GHIDRA_CHECKPOINT_DIR to a private absolute directory before starting REA (restart MCP after changing its startup environment).; Cancelling an active Ghidra request terminates its ephemeral database and discards session annotations. The selected target remains open; the next provider query imports the original artifact again.; Default-space addresses use lowercase 0x-prefixed hexadecimal; other address spaces use <percent-encoded-space>:0x<hex>.; This session uses Ghidra 12.2. The bridge is verified against 12.1.4; other 12.x (>=12.1) builds are accepted and the observed version is reported.; Pseudocode is Ghidra decompiler output, not original source and not text-equivalent to Hopper output.; External functions and functions without an analyzable body return null; other decompiler failures remain explicit.
// pseudocode: provider-specific; not original source


undefined8 FUN_0000b2e8(longlong param_1)

{
  undefined1 uVar1;
  char cVar2;
  char cVar3;
  short sVar4;
  undefined8 uVar5;
  undefined7 extraout_var;
  undefined7 extraout_var_00;
  undefined7 extraout_var_01;
  undefined7 extraout_var_02;
  undefined7 uVar6;
  ushort uVar7;
  undefined1 local_res8 [8];
  
  uVar1 = *(undefined1 *)(param_1 + 0x10);
  cVar2 = *(char *)(param_1 + 0x11);
  local_res8[0] = 0;
  uVar5 = FUN_00007640(*(short *)(param_1 + 8));
  sVar4 = (short)uVar5;
  cVar3 = FUN_0000bbe8(uVar1,cVar2,0x42900100,0,sVar4 + 0x3b4U,local_res8,10);
  if (cVar3 == '\0') {
    FUN_00007df0(sVar4 + 0x3b4U,(uint *)(param_1 + 0x3b4),4);
  }
  cVar3 = FUN_0000bbe8(uVar1,cVar2,0x45900103,0,sVar4 + 0x3b8U,local_res8,10);
  if (cVar3 == '\0') {
    FUN_00007df0(sVar4 + 0x3b8U,(uint *)(param_1 + 0x3b8),6);
  }
  uVar6 = 0;
  uVar7 = *(ushort *)(param_1 + 0xc) & 0xff;
  if ((uVar7 == 0x14) || (uVar7 == 0xe)) {
    uVar5 = FUN_00007640(*(short *)(param_1 + 8));
    uVar7 = (short)uVar5 + 0x3e0;
    cVar3 = FUN_0000bbe8(uVar1,cVar2,0x4090010a,0,uVar7,local_res8,10);
    uVar6 = extraout_var;
    if (cVar3 == '\0') {
      FUN_00007df0(uVar7,(uint *)(param_1 + 0x3bf),1);
      uVar6 = extraout_var_00;
    }
    if (0x13 < *(byte *)(param_1 + 0x128)) {
      cVar3 = FUN_0000bbe8(uVar1,cVar2,0x4f900010,0,sVar4 + 0x3d0U,local_res8,10);
      if (cVar3 == '\0') {
        FUN_00007df0(sVar4 + 0x3d0U,(uint *)(param_1 + 0x3d0),0x10);
      }
      cVar3 = FUN_0000bbe8(uVar1,cVar2,0x40900115,0,sVar4 + 0x3e0U,local_res8,10);
      uVar6 = extraout_var_01;
      if (cVar3 == '\0') {
        FUN_00007df0(sVar4 + 0x3e0U,(uint *)(param_1 + 0x3cc),1);
        uVar6 = extraout_var_02;
      }
    }
  }
  return CONCAT71(uVar6,cVar3);
}

