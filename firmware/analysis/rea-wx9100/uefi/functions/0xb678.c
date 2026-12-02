// rea decompile_all
// name: FUN_0000b678
// address: 0xb678
// body: available
// range: 0xb678-0xb7f4 inclusive
// non_contiguous: false
// provider: Ghidra 12.2 (ghidra)
// analysis_profile: b722ba9b533187cab24b8570d037a38800b27dcb998dd0477927ae67009e267f
// limitations: The session serves operations only after Ghidra reports default auto-analysis complete; incomplete analysis does not expose partial results.; Ghidra Program checkpoint mode is disabled: closing discards metadata edits; original executable bytes are unchanged. For stock ELF/PE/Mach-O on Linux/macOS, set REA_GHIDRA_CHECKPOINT_DIR to a private absolute directory before starting REA (restart MCP after changing its startup environment).; Cancelling an active Ghidra request terminates its ephemeral database and discards session annotations. The selected target remains open; the next provider query imports the original artifact again.; Default-space addresses use lowercase 0x-prefixed hexadecimal; other address spaces use <percent-encoded-space>:0x<hex>.; This session uses Ghidra 12.2. The bridge is verified against 12.1.4; other 12.x (>=12.1) builds are accepted and the observed version is reported.; Pseudocode is Ghidra decompiler output, not original source and not text-equivalent to Hopper output.; External functions and functions without an analyzable body return null; other decompiler failures remain explicit.
// pseudocode: provider-specific; not original source


ulonglong FUN_0000b678(longlong param_1)

{
  undefined1 uVar1;
  byte bVar2;
  char cVar3;
  char cVar4;
  undefined7 extraout_var;
  undefined8 uVar5;
  ulonglong uVar6;
  undefined7 extraout_var_00;
  ushort uVar7;
  undefined1 local_res8 [8];
  
  FUN_0000a884('\f',param_1);
  *(undefined1 *)(param_1 + 0x147) = 1;
  bVar2 = FUN_000093d8(param_1 + 8);
  *(byte *)(param_1 + 0x146) = bVar2;
  if (bVar2 == 0) {
    return CONCAT71(extraout_var,0x10);
  }
  uVar5 = FUN_00007640(*(short *)(param_1 + 8));
  uVar1 = *(undefined1 *)(param_1 + 0x10);
  cVar4 = *(char *)(param_1 + 0x11);
  local_res8[0] = 0;
  *(undefined1 *)(param_1 + 0x147) = 2;
  uVar6 = FUN_0000b7f8(param_1);
  *(char *)(param_1 + 0x146) = (char)uVar6;
  if ((char)uVar6 != '\0') {
    uVar7 = *(ushort *)(param_1 + 0xc) & 0xff;
    if (uVar7 == 0x14) {
      return uVar6;
    }
    if (uVar7 == 0xe) {
      return uVar6;
    }
    *(undefined1 *)(param_1 + 0x147) = 3;
    FUN_0000b4e8(1,param_1);
    uVar6 = FUN_0000b7f8(param_1);
    *(char *)(param_1 + 0x146) = (char)uVar6;
    if ((char)uVar6 != '\0') {
      return uVar6;
    }
  }
  uVar7 = (short)uVar5 + 0x130;
  cVar3 = FUN_0000bbe8(uVar1,cVar4,0x4390000c,0,uVar7,local_res8,10);
  if (cVar3 == '\0') {
    FUN_00007df0(uVar7,(uint *)(param_1 + 0x130),4);
  }
  uVar7 = (short)uVar5 + 0x134;
  cVar4 = FUN_0000bbe8(uVar1,cVar4,0x41900020,0,uVar7,local_res8,10);
  uVar6 = CONCAT71(extraout_var_00,cVar4);
  if (cVar4 == '\0') {
    FUN_00007df0(uVar7,(uint *)(param_1 + 0x134),2);
    uVar6 = FUN_0000b578(param_1);
    uVar6 = uVar6 & 0xffffffffffffff00;
  }
  return uVar6;
}

