// rea decompile_all
// name: FUN_00004130
// address: 0x4130
// body: available
// range: 0x4130-0x4295 inclusive
// non_contiguous: false
// provider: Ghidra 12.2 (ghidra)
// analysis_profile: b722ba9b533187cab24b8570d037a38800b27dcb998dd0477927ae67009e267f
// limitations: The session serves operations only after Ghidra reports default auto-analysis complete; incomplete analysis does not expose partial results.; Ghidra Program checkpoint mode is disabled: closing discards metadata edits; original executable bytes are unchanged. For stock ELF/PE/Mach-O on Linux/macOS, set REA_GHIDRA_CHECKPOINT_DIR to a private absolute directory before starting REA (restart MCP after changing its startup environment).; Cancelling an active Ghidra request terminates its ephemeral database and discards session annotations. The selected target remains open; the next provider query imports the original artifact again.; Default-space addresses use lowercase 0x-prefixed hexadecimal; other address spaces use <percent-encoded-space>:0x<hex>.; This session uses Ghidra 12.2. The bridge is verified against 12.1.4; other 12.x (>=12.1) builds are accepted and the observed version is reported.; Pseudocode is Ghidra decompiler output, not original source and not text-equivalent to Hopper output.; External functions and functions without an analyzable body return null; other decompiler failures remain explicit.
// pseudocode: provider-specific; not original source


ulonglong FUN_00004130(ushort *param_1,longlong param_2)

{
  longlong lVar1;
  ulonglong uVar2;
  ushort uVar3;
  ushort uVar4;
  uint uVar5;
  char cVar6;
  
  cVar6 = *(char *)(param_2 + 0x2b8);
  if (((*(short *)(param_2 + 0x16) == 0) && (cVar6 != '\x13')) && (cVar6 != '\x14')) {
    if (cVar6 == '\x0e') {
      cVar6 = '\x01';
    }
    else {
      cVar6 = (*(char *)(param_2 + 0x2b4) == '\x03') + '\x02';
    }
  }
  else {
    cVar6 = '\0';
  }
  uVar4 = *(ushort *)(param_2 + 0xc);
  if (param_1[1] == 0) {
    uVar5 = 10000;
  }
  else {
    uVar5 = ((uint)*param_1 * 0xb) / 10;
  }
  uVar3 = 0x1b;
  lVar1 = FUN_00007d44(0x1b);
  if (*(byte *)(lVar1 + 2) < 4) {
    uVar2 = 50000;
  }
  else {
    uVar2 = (ulonglong)*(uint *)(lVar1 + 8);
  }
  if (uVar5 <= (uint)uVar2) {
    lVar1 = FUN_00007d44(uVar3);
    if (*(byte *)(lVar1 + 2) < 4) {
      uVar2 = 0;
    }
    else {
      uVar2 = (ulonglong)*(uint *)(lVar1 + 4);
    }
    if (((param_1[1] == 0) || (param_1[3] < 0x1e0)) ||
       (((param_1[0xc] & 0x80) != 0 && ((uVar2 & 8) == 0)))) goto LAB_00004268;
    if (cVar6 == '\0') {
      return (ulonglong)
             CONCAT11((char)(*param_1 >> 8),
                      (uint)*param_1 <=
                      ((uint)*(byte *)(param_2 + 0x2ba) *
                       *(int *)(param_2 + 0x254 + (ulonglong)*(byte *)(param_2 + 0x2b9) * 4) * 8) /
                      ((*(byte *)(param_2 + 0x2b5) + 2) * 6));
    }
    if (cVar6 == '\x02') {
      uVar2 = 0;
      uVar4 = uVar4 & 0xff;
      if ((uVar4 == 2) || (uVar4 == 4)) goto LAB_00004292;
      uVar2 = 0x4074;
    }
    else {
      if (cVar6 != '\x03') goto LAB_00004292;
      uVar2 = 0x7468;
    }
    if (*param_1 <= (ushort)uVar2) {
LAB_00004292:
      return CONCAT71((int7)(uVar2 >> 8),1);
    }
  }
LAB_00004268:
  return uVar2 & 0xffffffffffffff00;
}

