// rea decompile_all
// name: FUN_00006c9c
// address: 0x6c9c
// body: available
// range: 0x6c9c-0x6d82 inclusive
// non_contiguous: false
// provider: Ghidra 12.2 (ghidra)
// analysis_profile: b722ba9b533187cab24b8570d037a38800b27dcb998dd0477927ae67009e267f
// limitations: The session serves operations only after Ghidra reports default auto-analysis complete; incomplete analysis does not expose partial results.; Ghidra Program checkpoint mode is disabled: closing discards metadata edits; original executable bytes are unchanged. For stock ELF/PE/Mach-O on Linux/macOS, set REA_GHIDRA_CHECKPOINT_DIR to a private absolute directory before starting REA (restart MCP after changing its startup environment).; Cancelling an active Ghidra request terminates its ephemeral database and discards session annotations. The selected target remains open; the next provider query imports the original artifact again.; Default-space addresses use lowercase 0x-prefixed hexadecimal; other address spaces use <percent-encoded-space>:0x<hex>.; This session uses Ghidra 12.2. The bridge is verified against 12.1.4; other 12.x (>=12.1) builds are accepted and the observed version is reported.; Pseudocode is Ghidra decompiler output, not original source and not text-equivalent to Hopper output.; External functions and functions without an analyzable body return null; other decompiler failures remain explicit.
// pseudocode: provider-specific; not original source


void FUN_00006c9c(undefined8 param_1,char param_2)

{
  undefined8 local_res8;
  undefined4 local_res10 [2];
  undefined8 local_28;
  short local_20;
  undefined4 local_18;
  undefined2 local_14;
  undefined2 local_12;
  undefined1 local_10;
  undefined1 local_f;
  undefined1 local_e;
  undefined1 local_d;
  undefined1 local_c;
  undefined1 local_b;
  undefined1 local_a;
  undefined1 local_9;
  
  local_28 = 0;
  local_20 = 0;
  local_14 = 0xed36;
  local_12 = 0x49d0;
  local_18 = 0x79941ecd;
  local_10 = 0x81;
  local_f = 0x24;
  local_e = 0xe4;
  local_d = 0xc3;
  local_c = 0x1a;
  local_b = 199;
  local_a = 0x5c;
  local_9 = 0xd4;
  local_res8 = 10;
  local_res10[0] = 6;
  (**(code **)(DAT_0000e8d0 + 0x48))(L"AmdAcpiVar",&local_18,local_res10,&local_res8,&local_28);
  if (param_2 == '\0') {
    local_20 = local_20 + 1;
  }
  else {
    local_20 = 1;
  }
  local_28 = param_1;
  (**(code **)(DAT_0000e8d0 + 0x58))(L"AmdAcpiVar",&local_18,local_res10[0],local_res8,&local_28);
  return;
}

