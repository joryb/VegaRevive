// rea decompile_all
// name: FUN_00003888
// address: 0x3888
// body: available
// range: 0x3888-0x3965 inclusive
// non_contiguous: false
// provider: Ghidra 12.2 (ghidra)
// analysis_profile: b722ba9b533187cab24b8570d037a38800b27dcb998dd0477927ae67009e267f
// limitations: The session serves operations only after Ghidra reports default auto-analysis complete; incomplete analysis does not expose partial results.; Ghidra Program checkpoint mode is disabled: closing discards metadata edits; original executable bytes are unchanged. For stock ELF/PE/Mach-O on Linux/macOS, set REA_GHIDRA_CHECKPOINT_DIR to a private absolute directory before starting REA (restart MCP after changing its startup environment).; Cancelling an active Ghidra request terminates its ephemeral database and discards session annotations. The selected target remains open; the next provider query imports the original artifact again.; Default-space addresses use lowercase 0x-prefixed hexadecimal; other address spaces use <percent-encoded-space>:0x<hex>.; This session uses Ghidra 12.2. The bridge is verified against 12.1.4; other 12.x (>=12.1) builds are accepted and the observed version is reported.; Pseudocode is Ghidra decompiler output, not original source and not text-equivalent to Hopper output.; External functions and functions without an analyzable body return null; other decompiler failures remain explicit.
// pseudocode: provider-specific; not original source


undefined8 FUN_00003888(ushort param_1,short *param_2)

{
  ushort uVar1;
  uint uVar2;
  undefined4 uVar3;
  undefined8 uVar4;
  undefined4 extraout_var;
  char *pcVar5;
  undefined4 extraout_var_00;
  uint uVar6;
  
  FUN_00008318(0xf000,0,0xf000,0);
  uVar1 = 0;
  uVar6 = 0;
  while (uVar1 = FUN_000043d4(uVar1), uVar1 != 0) {
    if ((param_1 & uVar1) != 0) {
      uVar4 = FUN_00003b1c(uVar1,param_2);
      if ((char)uVar4 == '\0') {
        param_1 = param_1 & ~uVar1;
      }
      else {
        pcVar5 = FUN_00004298(uVar1);
        if (uVar6 <= *(uint *)(pcVar5 + 0x2d8)) {
          uVar6 = *(uint *)(pcVar5 + 0x2d8);
        }
      }
    }
  }
  uVar2 = FUN_000075c0(3);
  uVar4 = CONCAT44(extraout_var,uVar2);
  if ((uVar2 & 0xfff) != 0) {
    pcVar5 = FUN_00004354((char *)0x0);
    *(uint *)(pcVar5 + 0x2d8) = uVar6;
    uVar3 = FUN_000075c0(3);
    uVar4 = CONCAT44(extraout_var_00,uVar3);
    if (pcVar5[0x31c] != '\0') {
      pcVar5[4] = pcVar5[4] | 2;
      pcVar5[0x31c] = '\0';
    }
  }
  return CONCAT62((int6)((ulonglong)uVar4 >> 0x10),param_1);
}

