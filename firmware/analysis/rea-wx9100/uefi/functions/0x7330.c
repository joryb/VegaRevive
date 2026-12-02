// rea decompile_all
// name: FUN_00007330
// address: 0x7330
// body: available
// range: 0x7330-0x7440 inclusive
// non_contiguous: false
// provider: Ghidra 12.2 (ghidra)
// analysis_profile: b722ba9b533187cab24b8570d037a38800b27dcb998dd0477927ae67009e267f
// limitations: The session serves operations only after Ghidra reports default auto-analysis complete; incomplete analysis does not expose partial results.; Ghidra Program checkpoint mode is disabled: closing discards metadata edits; original executable bytes are unchanged. For stock ELF/PE/Mach-O on Linux/macOS, set REA_GHIDRA_CHECKPOINT_DIR to a private absolute directory before starting REA (restart MCP after changing its startup environment).; Cancelling an active Ghidra request terminates its ephemeral database and discards session annotations. The selected target remains open; the next provider query imports the original artifact again.; Default-space addresses use lowercase 0x-prefixed hexadecimal; other address spaces use <percent-encoded-space>:0x<hex>.; This session uses Ghidra 12.2. The bridge is verified against 12.1.4; other 12.x (>=12.1) builds are accepted and the observed version is reported.; Pseudocode is Ghidra decompiler output, not original source and not text-equivalent to Hopper output.; External functions and functions without an analyzable body return null; other decompiler failures remain explicit.
// pseudocode: provider-specific; not original source


undefined2 FUN_00007330(void)

{
  uint uVar1;
  longlong lVar2;
  undefined8 uVar3;
  char *pcVar4;
  short sVar5;
  undefined2 uVar6;
  ushort local_res8 [8];
  ushort local_res18 [8];
  
  uVar1 = FUN_000075c0(3);
  lVar2 = FUN_00007d44(0x16);
  uVar6 = 0;
  if (*(byte *)(lVar2 + 3) < 4) {
    sVar5 = 0;
  }
  else {
    sVar5 = *(short *)(lVar2 + 4);
  }
  if (sVar5 != 0) {
    FUN_000083a0(0);
    FUN_000083cc(0,0);
    FUN_00007444();
    uVar3 = FUN_0000867c(local_res18,local_res8 + 4,local_res8);
    if ((char)uVar3 == '\x01') {
      FUN_000074f4(local_res8[0]);
    }
    pcVar4 = (char *)0x0;
    while (pcVar4 = FUN_000043a0((longlong)pcVar4), pcVar4 != (char *)0x0) {
      if ((uVar1 & 0xfff) != 0) {
        FUN_0000a808((longlong)pcVar4);
      }
      FUN_00009730('\a',(longlong)pcVar4);
      if (*(short *)(pcVar4 + 0x16) == 0) {
        if (pcVar4[0xc] == '\x14') {
          local_res8[0] = 0;
          local_res8[1] = 0;
          local_res8[2] = 0;
          local_res8[3] = 0;
          FUN_00007dac((longlong)local_res8,0x4b);
        }
      }
      else {
        FUN_0000968c(7,(longlong)pcVar4);
      }
    }
    if ((uVar1 & 0xfff) != 0) {
      FUN_00008318(0xf000,0,0xf000,0);
      FUN_0000b880();
    }
    lVar2 = FUN_00007d44(0x16);
    if (3 < *(byte *)(lVar2 + 3)) {
      uVar6 = *(undefined2 *)(lVar2 + 4);
    }
  }
  return uVar6;
}

