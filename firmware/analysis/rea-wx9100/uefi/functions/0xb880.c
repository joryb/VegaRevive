// rea decompile_all
// name: FUN_0000b880
// address: 0xb880
// body: available
// range: 0xb880-0xb946 inclusive
// non_contiguous: false
// provider: Ghidra 12.2 (ghidra)
// analysis_profile: b722ba9b533187cab24b8570d037a38800b27dcb998dd0477927ae67009e267f
// limitations: The session serves operations only after Ghidra reports default auto-analysis complete; incomplete analysis does not expose partial results.; Ghidra Program checkpoint mode is disabled: closing discards metadata edits; original executable bytes are unchanged. For stock ELF/PE/Mach-O on Linux/macOS, set REA_GHIDRA_CHECKPOINT_DIR to a private absolute directory before starting REA (restart MCP after changing its startup environment).; Cancelling an active Ghidra request terminates its ephemeral database and discards session annotations. The selected target remains open; the next provider query imports the original artifact again.; Default-space addresses use lowercase 0x-prefixed hexadecimal; other address spaces use <percent-encoded-space>:0x<hex>.; This session uses Ghidra 12.2. The bridge is verified against 12.1.4; other 12.x (>=12.1) builds are accepted and the observed version is reported.; Pseudocode is Ghidra decompiler output, not original source and not text-equivalent to Hopper output.; External functions and functions without an analyzable body return null; other decompiler failures remain explicit.
// pseudocode: provider-specific; not original source


void FUN_0000b880(void)

{
  byte bVar1;
  longlong lVar2;
  ushort uVar3;
  byte bVar4;
  byte bVar5;
  byte local_res8 [8];
  byte local_res10 [8];
  
  lVar2 = FUN_00007d44(0x1b);
  bVar5 = 6;
  if (3 < *(byte *)(lVar2 + 2)) {
    bVar5 = *(byte *)(lVar2 + 0x2d);
  }
  bVar4 = 0;
  while( true ) {
    uVar3 = 0x1b;
    lVar2 = FUN_00007d44(0x1b);
    if (*(byte *)(lVar2 + 2) < 4) {
      bVar1 = 6;
    }
    else {
      bVar1 = *(byte *)(lVar2 + 0x2a);
    }
    if (bVar1 <= bVar4) break;
    lVar2 = FUN_00007d44(uVar3);
    if (*(byte *)(lVar2 + 2) < 4) {
      bVar1 = 2;
    }
    else {
      bVar1 = *(byte *)(lVar2 + 0x2b);
    }
    if (bVar4 < bVar1) {
      local_res8[3] = 0;
      local_res8[1] = 0;
      local_res8[2] = 0;
      local_res8[0] = bVar4;
      FUN_00007dac((longlong)local_res8,0x17);
    }
    local_res10[3] = 0;
    local_res10[1] = 0;
    local_res10[2] = 0;
    local_res10[0] = bVar4;
    FUN_00007dac((longlong)local_res10,0x23);
    bVar4 = bVar4 + 1;
  }
  bVar4 = 0x14;
  if (0x13 < bVar5 + 0x14) {
    do {
      FUN_0000c064(bVar4,0,'\x03');
      bVar4 = bVar4 + 1;
    } while ((uint)bVar4 <= bVar5 + 0x14);
  }
  return;
}

