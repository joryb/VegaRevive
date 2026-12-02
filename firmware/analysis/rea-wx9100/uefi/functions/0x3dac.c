// rea decompile_all
// name: FUN_00003dac
// address: 0x3dac
// body: available
// range: 0x3dac-0x3e72 inclusive
// non_contiguous: false
// provider: Ghidra 12.2 (ghidra)
// analysis_profile: b722ba9b533187cab24b8570d037a38800b27dcb998dd0477927ae67009e267f
// limitations: The session serves operations only after Ghidra reports default auto-analysis complete; incomplete analysis does not expose partial results.; Ghidra Program checkpoint mode is disabled: closing discards metadata edits; original executable bytes are unchanged. For stock ELF/PE/Mach-O on Linux/macOS, set REA_GHIDRA_CHECKPOINT_DIR to a private absolute directory before starting REA (restart MCP after changing its startup environment).; Cancelling an active Ghidra request terminates its ephemeral database and discards session annotations. The selected target remains open; the next provider query imports the original artifact again.; Default-space addresses use lowercase 0x-prefixed hexadecimal; other address spaces use <percent-encoded-space>:0x<hex>.; This session uses Ghidra 12.2. The bridge is verified against 12.1.4; other 12.x (>=12.1) builds are accepted and the observed version is reported.; Pseudocode is Ghidra decompiler output, not original source and not text-equivalent to Hopper output.; External functions and functions without an analyzable body return null; other decompiler failures remain explicit.
// pseudocode: provider-specific; not original source


ulonglong FUN_00003dac(longlong param_1)

{
  char *pcVar1;
  char *pcVar2;
  int iVar3;
  char cVar4;
  char local_res8 [8];
  
  cVar4 = '\0';
  iVar3 = 0;
  local_res8[0] = '\0';
  local_res8[1] = '\0';
  local_res8[2] = '\0';
  local_res8[3] = '\0';
  local_res8[4] = '\0';
  local_res8[5] = '\0';
  local_res8[6] = '\0';
  local_res8[7] = 0;
  pcVar1 = (char *)FUN_00007d44(0x1b);
  if (3 < (byte)pcVar1[2]) {
    pcVar1 = (char *)FUN_00009878(*(short *)(param_1 + 0x14));
    if ((char)pcVar1 == '\0') {
      cVar4 = '\x03';
    }
    else {
      cVar4 = (char)pcVar1 + '\b';
    }
    local_res8[1] = 0xff;
    local_res8[0] = cVar4;
  }
  if (cVar4 != -1) {
    pcVar2 = local_res8;
    do {
      pcVar1 = FUN_00004354((char *)0x0);
      if (pcVar1 == (char *)0x0) {
LAB_00003e62:
        *(char *)(param_1 + 0x33c) = local_res8[iVar3];
        return 1;
      }
      cVar4 = *pcVar2;
      do {
        if (pcVar1[0x33c] == cVar4) break;
        pcVar1 = FUN_00004354(pcVar1);
      } while (pcVar1 != (char *)0x0);
      if (pcVar1 == (char *)0x0) goto LAB_00003e62;
      pcVar2 = pcVar2 + 1;
      iVar3 = iVar3 + 1;
    } while (*pcVar2 != -1);
  }
  return (ulonglong)pcVar1 & 0xffffffffffffff00;
}

