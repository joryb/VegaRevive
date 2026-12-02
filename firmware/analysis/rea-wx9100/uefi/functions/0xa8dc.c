// rea decompile_all
// name: FUN_0000a8dc
// address: 0xa8dc
// body: available
// range: 0xa8dc-0xac19 inclusive
// non_contiguous: false
// provider: Ghidra 12.2 (ghidra)
// analysis_profile: b722ba9b533187cab24b8570d037a38800b27dcb998dd0477927ae67009e267f
// limitations: The session serves operations only after Ghidra reports default auto-analysis complete; incomplete analysis does not expose partial results.; Ghidra Program checkpoint mode is disabled: closing discards metadata edits; original executable bytes are unchanged. For stock ELF/PE/Mach-O on Linux/macOS, set REA_GHIDRA_CHECKPOINT_DIR to a private absolute directory before starting REA (restart MCP after changing its startup environment).; Cancelling an active Ghidra request terminates its ephemeral database and discards session annotations. The selected target remains open; the next provider query imports the original artifact again.; Default-space addresses use lowercase 0x-prefixed hexadecimal; other address spaces use <percent-encoded-space>:0x<hex>.; This session uses Ghidra 12.2. The bridge is verified against 12.1.4; other 12.x (>=12.1) builds are accepted and the observed version is reported.; Pseudocode is Ghidra decompiler output, not original source and not text-equivalent to Hopper output.; External functions and functions without an analyzable body return null; other decompiler failures remain explicit.
// pseudocode: provider-specific; not original source


ulonglong FUN_0000a8dc(longlong param_1,uint *param_2,char param_3,ushort param_4)

{
  short sVar1;
  ushort uVar2;
  byte bVar3;
  char cVar4;
  undefined1 uVar5;
  char cVar6;
  uint uVar7;
  undefined8 uVar8;
  undefined7 extraout_var;
  undefined4 extraout_var_03;
  undefined7 extraout_var_00;
  undefined7 extraout_var_01;
  undefined7 extraout_var_02;
  ulonglong uVar9;
  uint uVar10;
  ushort uVar11;
  byte local_res18 [8];
  undefined1 local_res20 [8];
  undefined8 in_stack_ffffffffffffff90;
  undefined1 local_58 [4];
  uint local_54 [5];
  
  uVar10 = (uint)param_4;
  local_54[0] = (uint)param_4;
  local_res18[0] = 0;
  local_res20[0] = 0;
  uVar8 = FUN_00007640(*(short *)(param_1 + 8));
  cVar6 = *(char *)(param_1 + 0x11);
  uVar5 = *(undefined1 *)(param_1 + 0x10);
  sVar1 = *(short *)(param_1 + 0x16);
  uVar2 = (short)uVar8 + 0x28;
  if (param_3 == '\x02') {
    bVar3 = FUN_000093d8(param_1 + 8);
    uVar8 = CONCAT71(extraout_var,bVar3);
    if (bVar3 == 0) {
LAB_0000a947:
      return CONCAT71((int7)((ulonglong)uVar8 >> 8),1);
    }
    if ((*(byte *)(param_1 + 0x135) & 1) != 0) {
      local_58[0] = 0;
      local_54[1] = 4;
      FUN_0000bbe8(*(undefined1 *)(param_1 + 0x10),*(char *)(param_1 + 0x11),0x50800111,
                   (longlong)(local_54 + 1),0,local_58,10);
    }
    if (sVar1 != 0) {
      FUN_0000968c(0x14,param_1);
    }
    if (((char)sVar1 == '\"') || ((*(byte *)(param_1 + 0x12d) & 6) == 2)) {
      uVar11 = 1000;
    }
    else {
      uVar11 = 400;
    }
    do {
      *(short *)(param_1 + 0x144) = (short)uVar10;
      *(undefined1 *)(param_1 + 0x147) = 4;
      cVar4 = FUN_0000bbe8(uVar5,cVar6,0x50400050,(longlong)local_54,0,local_res18,400);
      uVar10 = local_54[0];
      *(char *)(param_1 + 0x146) = cVar4;
      sVar1 = (short)local_54[0];
      if (cVar4 != '\0') {
LAB_0000ab6e:
        uVar5 = FUN_0000bbe8(uVar5,cVar6,0x30100050,0,sVar1 + uVar2,local_res20,400);
        uVar8 = CONCAT71(extraout_var_01,uVar5);
        *(undefined1 *)(param_1 + 0x146) = uVar5;
        goto LAB_0000a947;
      }
      *(undefined1 *)(param_1 + 0x147) = 5;
      cVar4 = FUN_0000bbe8(uVar5,cVar6,0x4f500050,0,uVar2 + (short)local_54[0],local_res18,uVar11);
      *(char *)(param_1 + 0x146) = cVar4;
      if (cVar4 != '\0') goto LAB_0000ab6e;
      if (uVar10 == 0) {
        uVar7 = FUN_0000a350(uVar2);
        uVar8 = CONCAT44(extraout_var_03,uVar7);
        if (uVar7 == 0) {
          *(undefined1 *)(param_1 + 0x147) = 6;
          goto LAB_0000a947;
        }
      }
      bVar3 = local_res18[0];
      uVar10 = uVar10 + local_res18[0];
      *(undefined1 *)(param_1 + 0x147) = 7;
      local_54[0] = uVar10;
      cVar4 = FUN_0000bbe8(uVar5,cVar6,0x30100050,0,uVar2 + (short)uVar10,local_res20,400);
      uVar8 = CONCAT71(extraout_var_00,cVar4);
      *(char *)(param_1 + 0x146) = cVar4;
      if (cVar4 != '\0') goto LAB_0000a947;
      if (bVar3 == 0) {
        *(undefined1 *)(param_1 + 0x147) = 10;
        goto LAB_0000a947;
      }
    } while (uVar10 - param_4 < 0x80);
    *(undefined1 *)(param_1 + 0x147) = 8;
  }
  else {
    if (sVar1 != 0) {
      FUN_0000968c(0x14,param_1);
    }
    uVar8 = CONCAT71((int7)((ulonglong)in_stack_ffffffffffffff90 >> 8),0x32);
    cVar6 = FUN_0000bb94(uVar5,0xa0,0x80,0,(char)param_4,uVar8,param_4 + uVar2);
    if (cVar6 == '\x02') {
      cVar6 = FUN_0000bb94(uVar5,0xa2,0x80,0,(char)param_4,
                           CONCAT71((int7)((ulonglong)uVar8 >> 8),0x32),param_4 + uVar2);
      uVar8 = CONCAT71(extraout_var_02,cVar6);
      if (cVar6 == '\x02') goto LAB_0000a947;
    }
  }
  uVar9 = FUN_00007df0(param_4 + uVar2,param_2,0x80);
  return uVar9 & 0xffffffffffffff00;
}

