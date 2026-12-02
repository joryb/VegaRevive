// rea decompile_all
// name: FUN_0000a620
// address: 0xa620
// body: available
// range: 0xa620-0xa76c inclusive
// non_contiguous: false
// provider: Ghidra 12.2 (ghidra)
// analysis_profile: b722ba9b533187cab24b8570d037a38800b27dcb998dd0477927ae67009e267f
// limitations: The session serves operations only after Ghidra reports default auto-analysis complete; incomplete analysis does not expose partial results.; Ghidra Program checkpoint mode is disabled: closing discards metadata edits; original executable bytes are unchanged. For stock ELF/PE/Mach-O on Linux/macOS, set REA_GHIDRA_CHECKPOINT_DIR to a private absolute directory before starting REA (restart MCP after changing its startup environment).; Cancelling an active Ghidra request terminates its ephemeral database and discards session annotations. The selected target remains open; the next provider query imports the original artifact again.; Default-space addresses use lowercase 0x-prefixed hexadecimal; other address spaces use <percent-encoded-space>:0x<hex>.; This session uses Ghidra 12.2. The bridge is verified against 12.1.4; other 12.x (>=12.1) builds are accepted and the observed version is reported.; Pseudocode is Ghidra decompiler output, not original source and not text-equivalent to Hopper output.; External functions and functions without an analyzable body return null; other decompiler failures remain explicit.
// pseudocode: provider-specific; not original source


void FUN_0000a620(longlong param_1)

{
  ushort uVar1;
  uint uVar2;
  undefined8 uVar3;
  char cVar4;
  undefined1 local_res8;
  undefined2 local_res9;
  undefined1 local_resb;
  
  local_resb = 0;
  local_res8 = *(undefined1 *)(param_1 + 0x2d4);
  local_res9 = 1;
  FUN_00007dac((longlong)&local_res8,0x23);
  local_res8 = *(undefined1 *)(param_1 + 0x2d4);
  local_resb = 0;
  local_res9 = 0;
  FUN_00007dac((longlong)&local_res8,0x2c);
  uVar1 = *(ushort *)(param_1 + 0xc) & 0xff;
  if ((uVar1 == 0x14) || (uVar1 == 0xe)) {
    local_res9._1_1_ = 1;
  }
  else {
    local_res9._1_1_ = *(undefined1 *)(param_1 + 0x340);
  }
  local_res8 = *(undefined1 *)(param_1 + 0x2d4);
  local_res9 = CONCAT11(local_res9._1_1_,*(undefined1 *)(param_1 + 0x33c));
  local_resb = *(undefined1 *)(param_1 + 0x342);
  FUN_00007dac((longlong)&local_res8,0x2a);
  FUN_000095bc(0xf,param_1);
  uVar2 = FUN_000075c0(2);
  if ((uVar2 >> 0x10 & 1) != 0) {
    return;
  }
  if ((*(short *)(param_1 + 0x16) != 0) && (*(char *)(param_1 + 4) != '\x01')) {
    FUN_0000968c(0xf,param_1);
  }
  if (*(char *)(param_1 + 0x340) == '\0') {
    uVar3 = FUN_0000b578(param_1);
    if ((char)uVar3 == '\0') {
      FUN_0000ac1c(param_1);
    }
    else {
      *(undefined1 *)(param_1 + 0x3ae) = 2;
    }
    FUN_000095bc(0xd,param_1);
    if (*(char *)(param_1 + 0xc) != '\x14') goto LAB_0000a756;
    cVar4 = '\x03';
  }
  else {
    cVar4 = '\x01';
  }
  FUN_00009730(cVar4,param_1);
LAB_0000a756:
  if (*(short *)(param_1 + 0x16) != 0) {
    FUN_0000968c(1,param_1);
  }
  return;
}

