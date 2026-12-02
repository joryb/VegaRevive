// rea decompile_all
// name: FUN_00003968
// address: 0x3968
// body: available
// range: 0x3968-0x3b19 inclusive
// non_contiguous: false
// provider: Ghidra 12.2 (ghidra)
// analysis_profile: b722ba9b533187cab24b8570d037a38800b27dcb998dd0477927ae67009e267f
// limitations: The session serves operations only after Ghidra reports default auto-analysis complete; incomplete analysis does not expose partial results.; Ghidra Program checkpoint mode is disabled: closing discards metadata edits; original executable bytes are unchanged. For stock ELF/PE/Mach-O on Linux/macOS, set REA_GHIDRA_CHECKPOINT_DIR to a private absolute directory before starting REA (restart MCP after changing its startup environment).; Cancelling an active Ghidra request terminates its ephemeral database and discards session annotations. The selected target remains open; the next provider query imports the original artifact again.; Default-space addresses use lowercase 0x-prefixed hexadecimal; other address spaces use <percent-encoded-space>:0x<hex>.; This session uses Ghidra 12.2. The bridge is verified against 12.1.4; other 12.x (>=12.1) builds are accepted and the observed version is reported.; Pseudocode is Ghidra decompiler output, not original source and not text-equivalent to Hopper output.; External functions and functions without an analyzable body return null; other decompiler failures remain explicit.
// pseudocode: provider-specific; not original source


undefined8 FUN_00003968(ushort param_1)

{
  char cVar1;
  char cVar2;
  ushort uVar3;
  undefined4 uVar4;
  ulonglong uVar5;
  undefined8 uVar6;
  char *pcVar7;
  undefined6 extraout_var;
  ushort uVar8;
  
  uVar4 = FUN_000075c0(3);
  FUN_00008318(0xf000,0,0xf000,0);
  uVar3 = 0;
  uVar8 = param_1;
  while (uVar3 = FUN_000043d4(uVar3), uVar3 != 0) {
    pcVar7 = FUN_00004298(uVar3);
    if ((uVar8 & uVar3) != 0) {
      cVar1 = pcVar7[4];
      pcVar7[0x33e] = pcVar7[0x340];
      pcVar7[0x33d] = pcVar7[0x33c];
      pcVar7[0x33f] = pcVar7[0x34c];
      pcVar7[0x2d6] = pcVar7[0x2d4];
      cVar2 = pcVar7[0x2b8];
      if (((*(short *)(pcVar7 + 0x16) == 0) && (cVar2 != '\x13')) && (cVar2 != '\x14')) {
        if (cVar2 == '\x0e') {
          cVar2 = '\x01';
        }
        else {
          cVar2 = (pcVar7[0x2b4] == '\x03') + '\x02';
        }
      }
      else {
        cVar2 = '\0';
      }
      pcVar7[0x340] = cVar2;
      uVar5 = FUN_00003e74((longlong)pcVar7);
      if ((((char)uVar5 == '\0') || (uVar6 = FUN_00003f74((longlong)pcVar7), (char)uVar6 == '\0'))
         || ((uVar6 = FUN_00003ce8((longlong)pcVar7), (char)uVar6 != '\0' ||
             (uVar6 = FUN_00003dac((longlong)pcVar7), (char)uVar6 == '\0')))) {
        uVar8 = uVar8 & ~uVar3;
      }
      FUN_00008318(~uVar3,uVar3,0xffff,0);
      pcVar7[4] = cVar1;
    }
  }
  FUN_00008318(0xf000,0,(ushort)uVar4 & 0xfff,0);
  uVar3 = 0;
  while (uVar3 = FUN_000043d4(uVar3), uVar3 != 0) {
    pcVar7 = FUN_00004298(uVar3);
    if ((uVar3 & param_1) != 0) {
      pcVar7[0x340] = pcVar7[0x33e];
      pcVar7[0x33c] = pcVar7[0x33d];
      pcVar7[0x34c] = pcVar7[0x33f];
      pcVar7[0x2d4] = pcVar7[0x2d6];
    }
  }
  return CONCAT62(extraout_var,uVar8);
}

