// rea decompile_all
// name: FUN_00009530
// address: 0x9530
// body: available
// range: 0x9530-0x95bb inclusive
// non_contiguous: false
// provider: Ghidra 12.2 (ghidra)
// analysis_profile: b722ba9b533187cab24b8570d037a38800b27dcb998dd0477927ae67009e267f
// limitations: The session serves operations only after Ghidra reports default auto-analysis complete; incomplete analysis does not expose partial results.; Ghidra Program checkpoint mode is disabled: closing discards metadata edits; original executable bytes are unchanged. For stock ELF/PE/Mach-O on Linux/macOS, set REA_GHIDRA_CHECKPOINT_DIR to a private absolute directory before starting REA (restart MCP after changing its startup environment).; Cancelling an active Ghidra request terminates its ephemeral database and discards session annotations. The selected target remains open; the next provider query imports the original artifact again.; Default-space addresses use lowercase 0x-prefixed hexadecimal; other address spaces use <percent-encoded-space>:0x<hex>.; This session uses Ghidra 12.2. The bridge is verified against 12.1.4; other 12.x (>=12.1) builds are accepted and the observed version is reported.; Pseudocode is Ghidra decompiler output, not original source and not text-equivalent to Hopper output.; External functions and functions without an analyzable body return null; other decompiler failures remain explicit.
// pseudocode: provider-specific; not original source


undefined1 * FUN_00009530(short param_1,char param_2)

{
  longlong lVar1;
  char *pcVar2;
  ushort uVar3;
  uint uVar4;
  byte bVar5;
  byte bVar6;
  
  uVar4 = 0;
  if (param_2 != '\0') {
    if (param_2 == '\x03') {
      return (undefined1 *)0x7468;
    }
    return (undefined1 *)0x8ca0;
  }
  lVar1 = FUN_00007748(param_1);
  if ((lVar1 == 0) || (pcVar2 = FUN_00007704(*(ushort *)(lVar1 + 2),'\x14'), pcVar2 == (char *)0x0))
  {
    bVar5 = 0;
  }
  else {
    bVar5 = (byte)*(undefined4 *)(pcVar2 + 2);
  }
  uVar3 = 0x1b;
  lVar1 = FUN_00007d44(0x1b);
  bVar6 = 4;
  if (3 < *(byte *)(lVar1 + 2)) {
    uVar4 = *(uint *)(lVar1 + 4);
  }
  if ((((bVar5 & 3) == 3) && ((uVar4 & 4) == 0)) &&
     ((lVar1 = FUN_00007d44(uVar3), *(byte *)(lVar1 + 2) < bVar6 || (49999 < *(uint *)(lVar1 + 8))))
     ) {
    return &LAB_0000d2f0;
  }
  return (undefined1 *)0x6978;
}

