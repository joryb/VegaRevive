// rea decompile_all
// name: FUN_0000b578
// address: 0xb578
// body: available
// range: 0xb578-0xb676 inclusive
// non_contiguous: false
// provider: Ghidra 12.2 (ghidra)
// analysis_profile: b722ba9b533187cab24b8570d037a38800b27dcb998dd0477927ae67009e267f
// limitations: The session serves operations only after Ghidra reports default auto-analysis complete; incomplete analysis does not expose partial results.; Ghidra Program checkpoint mode is disabled: closing discards metadata edits; original executable bytes are unchanged. For stock ELF/PE/Mach-O on Linux/macOS, set REA_GHIDRA_CHECKPOINT_DIR to a private absolute directory before starting REA (restart MCP after changing its startup environment).; Cancelling an active Ghidra request terminates its ephemeral database and discards session annotations. The selected target remains open; the next provider query imports the original artifact again.; Default-space addresses use lowercase 0x-prefixed hexadecimal; other address spaces use <percent-encoded-space>:0x<hex>.; This session uses Ghidra 12.2. The bridge is verified against 12.1.4; other 12.x (>=12.1) builds are accepted and the observed version is reported.; Pseudocode is Ghidra decompiler output, not original source and not text-equivalent to Hopper output.; External functions and functions without an analyzable body return null; other decompiler failures remain explicit.
// pseudocode: provider-specific; not original source


ulonglong FUN_0000b578(longlong param_1)

{
  char cVar1;
  byte bVar2;
  undefined8 uVar3;
  undefined7 extraout_var;
  ulonglong uVar4;
  undefined7 uVar5;
  byte bVar6;
  ushort uVar7;
  undefined1 local_res8 [8];
  
  FUN_0000e760((undefined4 *)(param_1 + 0x3b4),0,0x38);
  FUN_0000b2e8(param_1);
  FUN_0000b260(param_1);
  local_res8[0] = 0;
  uVar3 = FUN_00007640(*(short *)(param_1 + 8));
  uVar7 = (short)uVar3 + 0x3c8;
  cVar1 = FUN_0000bbe8(*(undefined1 *)(param_1 + 0x10),*(char *)(param_1 + 0x11),0x40900600,0,uVar7,
                       local_res8,10);
  uVar4 = CONCAT71(extraout_var,cVar1);
  if (cVar1 == '\0') {
    uVar4 = FUN_00007df0(uVar7,(uint *)(param_1 + 0x3c8),1);
  }
  if ((*(char *)(param_1 + 0x3c8) == '\x01') && ((*(byte *)(param_1 + 0x3c2) & 1) != 0)) {
    bVar6 = 0;
    if (*(char *)(param_1 + 0x341) != '\0') {
      do {
        uVar5 = (undefined7)(uVar4 >> 8);
        if (bVar6 == 0) {
          bVar2 = *(byte *)(param_1 + 0x3c0);
LAB_0000b62c:
          uVar4 = CONCAT71(uVar5,bVar2) & 0xffffffffffffff0f;
        }
        else {
          if (bVar6 == 1) {
            bVar2 = *(byte *)(param_1 + 0x3c0);
          }
          else {
            bVar2 = *(byte *)(param_1 + 0x3c1);
            if (bVar6 == 2) goto LAB_0000b62c;
          }
          uVar4 = CONCAT71(uVar5,bVar2 >> 4);
        }
        if ((char)uVar4 != '\a') goto LAB_0000b664;
        bVar6 = bVar6 + 1;
      } while (bVar6 < *(byte *)(param_1 + 0x341));
    }
    *(undefined1 *)(param_1 + 0x3ae) = 1;
    uVar4 = CONCAT71((int7)(uVar4 >> 8),1);
  }
  else {
LAB_0000b664:
    uVar4 = uVar4 & 0xffffffffffffff00;
    *(undefined1 *)(param_1 + 0x3ae) = 0;
  }
  return uVar4;
}

