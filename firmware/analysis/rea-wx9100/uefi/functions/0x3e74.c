// rea decompile_all
// name: FUN_00003e74
// address: 0x3e74
// body: available
// range: 0x3e74-0x3f70 inclusive
// non_contiguous: false
// provider: Ghidra 12.2 (ghidra)
// analysis_profile: b722ba9b533187cab24b8570d037a38800b27dcb998dd0477927ae67009e267f
// limitations: The session serves operations only after Ghidra reports default auto-analysis complete; incomplete analysis does not expose partial results.; Ghidra Program checkpoint mode is disabled: closing discards metadata edits; original executable bytes are unchanged. For stock ELF/PE/Mach-O on Linux/macOS, set REA_GHIDRA_CHECKPOINT_DIR to a private absolute directory before starting REA (restart MCP after changing its startup environment).; Cancelling an active Ghidra request terminates its ephemeral database and discards session annotations. The selected target remains open; the next provider query imports the original artifact again.; Default-space addresses use lowercase 0x-prefixed hexadecimal; other address spaces use <percent-encoded-space>:0x<hex>.; This session uses Ghidra 12.2. The bridge is verified against 12.1.4; other 12.x (>=12.1) builds are accepted and the observed version is reported.; Pseudocode is Ghidra decompiler output, not original source and not text-equivalent to Hopper output.; External functions and functions without an analyzable body return null; other decompiler failures remain explicit.
// pseudocode: provider-specific; not original source


ulonglong FUN_00003e74(longlong param_1)

{
  char *pcVar1;
  byte bVar2;
  uint uVar3;
  ulonglong uVar4;
  undefined8 uVar5;
  char *pcVar6;
  byte *pbVar7;
  int iVar8;
  byte local_res8 [8];
  
  local_res8[0] = 0;
  local_res8[1] = 0;
  local_res8[2] = 0;
  local_res8[3] = 0;
  local_res8[4] = 0;
  local_res8[5] = 0;
  local_res8[6] = 0;
  local_res8[7] = 0;
  uVar4 = FUN_00007d44(0x1b);
  if (*(byte *)(uVar4 + 2) < 4) {
    pcVar6 = (char *)(uVar4 & 0xffffffffffffff00);
  }
  else {
    if (*(char *)(param_1 + 0x340) == '\0') {
      local_res8[0] = 0xb;
      local_res8[1] = 3;
    }
    else {
      uVar5 = FUN_00009878(*(short *)(param_1 + 0x14));
      local_res8[1] = 4;
      local_res8[0] = (char)uVar5 + 0x14;
      uVar4 = CONCAT71((int7)((ulonglong)uVar5 >> 8),local_res8[0]);
    }
    pcVar6 = (char *)CONCAT71((int7)(uVar4 >> 8),1);
  }
  uVar3 = (uint)pcVar6;
  iVar8 = 0;
  if (((ulonglong)pcVar6 & 0xff) != 0) {
    pbVar7 = local_res8 + 1;
    do {
      bVar2 = pbVar7[-1];
      pcVar6 = (char *)0x0;
      do {
        pcVar6 = FUN_00004354(pcVar6);
        if (pcVar6 == (char *)0x0) break;
      } while (pcVar6[0x34c] != bVar2);
      if (pcVar6 == (char *)0x0) {
        pcVar6 = (char *)(longlong)iVar8;
        if (*(byte *)(param_1 + 0x34c) == local_res8[(longlong)pcVar6 * 2]) goto LAB_00003f6d;
        *(byte *)(param_1 + 0x34c) = local_res8[(longlong)pcVar6 * 2];
LAB_00003f69:
        *(byte *)(param_1 + 4) = *(byte *)(param_1 + 4) | 2;
LAB_00003f6d:
        return CONCAT71((int7)((ulonglong)pcVar6 >> 8),1);
      }
      if (((*pbVar7 & 1) != 0) &&
         (pcVar1 = pcVar6 + 0x340, pcVar6 = (char *)CONCAT71((int7)((ulonglong)pcVar6 >> 8),*pcVar1)
         , *(char *)(param_1 + 0x340) == *pcVar1)) {
        if (*(byte *)(param_1 + 0x34c) == local_res8[(longlong)iVar8 * 2]) goto LAB_00003f6d;
        *(byte *)(param_1 + 0x34c) = local_res8[(longlong)iVar8 * 2];
        goto LAB_00003f69;
      }
      iVar8 = iVar8 + 1;
      pbVar7 = pbVar7 + 2;
    } while (iVar8 < (int)(uVar3 & 0xff));
  }
  return (ulonglong)pcVar6 & 0xffffffffffffff00;
}

