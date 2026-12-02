// rea decompile_all
// name: FUN_00003b1c
// address: 0x3b1c
// body: available
// range: 0x3b1c-0x3ce5 inclusive
// non_contiguous: false
// provider: Ghidra 12.2 (ghidra)
// analysis_profile: b722ba9b533187cab24b8570d037a38800b27dcb998dd0477927ae67009e267f
// limitations: The session serves operations only after Ghidra reports default auto-analysis complete; incomplete analysis does not expose partial results.; Ghidra Program checkpoint mode is disabled: closing discards metadata edits; original executable bytes are unchanged. For stock ELF/PE/Mach-O on Linux/macOS, set REA_GHIDRA_CHECKPOINT_DIR to a private absolute directory before starting REA (restart MCP after changing its startup environment).; Cancelling an active Ghidra request terminates its ephemeral database and discards session annotations. The selected target remains open; the next provider query imports the original artifact again.; Default-space addresses use lowercase 0x-prefixed hexadecimal; other address spaces use <percent-encoded-space>:0x<hex>.; This session uses Ghidra 12.2. The bridge is verified against 12.1.4; other 12.x (>=12.1) builds are accepted and the observed version is reported.; Pseudocode is Ghidra decompiler output, not original source and not text-equivalent to Hopper output.; External functions and functions without an analyzable body return null; other decompiler failures remain explicit.
// pseudocode: provider-specific; not original source


ulonglong FUN_00003b1c(ushort param_1,short *param_2)

{
  ushort *puVar1;
  char cVar2;
  char *pcVar3;
  ulonglong uVar4;
  undefined8 uVar5;
  ushort *puVar6;
  uint uVar7;
  char cVar8;
  ushort uVar9;
  longlong lVar10;
  ushort uVar11;
  
  pcVar3 = FUN_00004298(param_1);
  pcVar3[4] = pcVar3[4] & 0xfd;
  cVar2 = pcVar3[0x2b8];
  cVar8 = '\x02';
  if (((*(short *)(pcVar3 + 0x16) == 0) && (cVar2 != '\x13')) && (cVar2 != '\x14')) {
    if (cVar2 == '\x0e') {
      cVar2 = '\x01';
    }
    else {
      cVar2 = (pcVar3[0x2b4] == '\x03') + '\x02';
    }
  }
  else {
    cVar2 = '\0';
  }
  if (pcVar3[0x340] != cVar2) {
    pcVar3[0x340] = cVar2;
    pcVar3[4] = pcVar3[4] | 2;
  }
  pcVar3[0x34d] = pcVar3[0x34c];
  pcVar3[0x2d5] = pcVar3[0x2d4];
  uVar4 = FUN_00003e74((longlong)pcVar3);
  if ((((char)uVar4 == '\0') || (uVar4 = FUN_00003f74((longlong)pcVar3), (char)uVar4 == '\0')) ||
     ((uVar4 = FUN_00003ce8((longlong)pcVar3), (char)uVar4 != '\0' ||
      (uVar4 = FUN_00003dac((longlong)pcVar3), (char)uVar4 == '\0')))) {
    pcVar3[0x34c] = pcVar3[0x34d];
    pcVar3[0x2d4] = pcVar3[0x2d5];
    return uVar4 & 0xffffffffffffff00;
  }
  puVar1 = (ushort *)(pcVar3 + 0x300);
  if (*(ushort *)(pcVar3 + 0x14c) != *puVar1) {
    pcVar3[4] = pcVar3[4] | 2;
  }
  lVar10 = 7;
  puVar6 = puVar1;
  do {
    *(undefined4 *)puVar6 =
         *(undefined4 *)(((longlong)(pcVar3 + 0x14c) - (longlong)puVar1) + (longlong)puVar6);
    puVar6 = puVar6 + 2;
    lVar10 = lVar10 + -1;
  } while (lVar10 != 0);
  if (*(short *)(pcVar3 + 0x302) == 0) {
    cVar8 = '\0';
  }
  else if ((*param_2 == *(short *)(pcVar3 + 0x302)) && (param_2[1] == *(short *)(pcVar3 + 0x306))) {
    cVar8 = '\x01';
  }
  pcVar3[0x2d0] = cVar8;
  FUN_00003fe4((longlong)pcVar3);
  pcVar3[0x2dc] = pcVar3[0x34c];
  if ((*(short *)(pcVar3 + 0x302) == 0) || (uVar7 = ((uint)*puVar1 * 0xb) / 10, uVar7 < 0x2711)) {
    uVar7 = 10000;
  }
  *(uint *)(pcVar3 + 0x2d8) = uVar7;
  if (pcVar3[0x2d4] == '\x01') {
    uVar9 = ~param_1;
    uVar11 = param_1;
  }
  else {
    uVar11 = 0;
    uVar9 = 0xffff;
  }
  uVar5 = FUN_00008318(~param_1,param_1,uVar9,uVar11);
  return CONCAT71((int7)((ulonglong)uVar5 >> 8),1);
}

