// rea decompile_all
// name: FUN_00005048
// address: 0x5048
// body: available
// range: 0x5048-0x5100 inclusive
// non_contiguous: false
// provider: Ghidra 12.2 (ghidra)
// analysis_profile: b722ba9b533187cab24b8570d037a38800b27dcb998dd0477927ae67009e267f
// limitations: The session serves operations only after Ghidra reports default auto-analysis complete; incomplete analysis does not expose partial results.; Ghidra Program checkpoint mode is disabled: closing discards metadata edits; original executable bytes are unchanged. For stock ELF/PE/Mach-O on Linux/macOS, set REA_GHIDRA_CHECKPOINT_DIR to a private absolute directory before starting REA (restart MCP after changing its startup environment).; Cancelling an active Ghidra request terminates its ephemeral database and discards session annotations. The selected target remains open; the next provider query imports the original artifact again.; Default-space addresses use lowercase 0x-prefixed hexadecimal; other address spaces use <percent-encoded-space>:0x<hex>.; This session uses Ghidra 12.2. The bridge is verified against 12.1.4; other 12.x (>=12.1) builds are accepted and the observed version is reported.; Pseudocode is Ghidra decompiler output, not original source and not text-equivalent to Hopper output.; External functions and functions without an analyzable body return null; other decompiler failures remain explicit.
// pseudocode: provider-specific; not original source


undefined8 FUN_00005048(void)

{
  uint uVar1;
  uint uVar2;
  undefined8 uVar3;
  longlong lVar4;
  longlong lVar5;
  
  lVar5 = DAT_0000e7e8;
  uVar3 = FUN_0000e2ec(4,0x2ff4);
  *(undefined8 *)(lVar5 + 0x58) = uVar3;
  lVar5 = *(longlong *)(DAT_0000e7e8 + 0x58);
  lVar4 = FUN_00007d44(4);
  uVar1 = *(uint *)(lVar4 + 8);
  *(uint *)(lVar5 + 0x2f10) = uVar1;
  uVar2 = *(uint *)(lVar4 + 0xc);
  *(uint *)(lVar5 + 0x2f14) = uVar2;
  *(uint *)(lVar5 + 0x2f18) = (uint)*(ushort *)(lVar4 + 0x1c);
  *(uint *)(lVar5 + 0x2f1c) = (uint)*(ushort *)(lVar4 + 0x1e);
  *(uint *)(lVar5 + 0x2f20) = (uint)*(ushort *)(lVar4 + 0x20);
  FUN_00007ef0(uVar1,uVar2);
  lVar5 = FUN_00007d44(4);
  if ((*(byte *)(lVar5 + 2) < 3) || ((*(byte *)(lVar5 + 0x10) & 1) == 0)) {
    lVar5 = FUN_00007d44(0x16);
    if (3 < *(byte *)(lVar5 + 3)) {
      FUN_00007828();
    }
    lVar5 = FUN_00007d44(4);
    *(uint *)(lVar5 + 0x10) = *(uint *)(lVar5 + 0x10) | 1;
  }
  uVar3 = FUN_00004498();
  return CONCAT71((int7)((ulonglong)uVar3 >> 8),1);
}

