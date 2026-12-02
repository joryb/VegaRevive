// rea decompile_all
// name: switchD_0000cb3c::caseD_6
// address: 0xc4e0
// body: available
// range: 0xc4e0-0xc578 inclusive
// non_contiguous: false
// provider: Ghidra 12.2 (ghidra)
// analysis_profile: b722ba9b533187cab24b8570d037a38800b27dcb998dd0477927ae67009e267f
// limitations: The session serves operations only after Ghidra reports default auto-analysis complete; incomplete analysis does not expose partial results.; Ghidra Program checkpoint mode is disabled: closing discards metadata edits; original executable bytes are unchanged. For stock ELF/PE/Mach-O on Linux/macOS, set REA_GHIDRA_CHECKPOINT_DIR to a private absolute directory before starting REA (restart MCP after changing its startup environment).; Cancelling an active Ghidra request terminates its ephemeral database and discards session annotations. The selected target remains open; the next provider query imports the original artifact again.; Default-space addresses use lowercase 0x-prefixed hexadecimal; other address spaces use <percent-encoded-space>:0x<hex>.; This session uses Ghidra 12.2. The bridge is verified against 12.1.4; other 12.x (>=12.1) builds are accepted and the observed version is reported.; Pseudocode is Ghidra decompiler output, not original source and not text-equivalent to Hopper output.; External functions and functions without an analyzable body return null; other decompiler failures remain explicit.
// pseudocode: provider-specific; not original source


uint switchD_0000cb3c::caseD_6(longlong *param_1)

{
  longlong *plVar1;
  ushort uVar2;
  uint local_res8 [8];
  
  *(uint *)(param_1 + 4) = (uint)**(ushort **)(param_1[1] + 8);
  plVar1 = (longlong *)(param_1[1] + 8);
  *plVar1 = *plVar1 + 2;
  *(uint *)(param_1 + 4) = (int)param_1[4] + (uint)*(ushort *)((longlong)param_1 + 0x2c);
  uVar2 = *(ushort *)((longlong)param_1 + 0x46) >> 9 & 3;
  if (uVar2 == 1) {
    local_res8[0] = (**(code **)((ulonglong)*(byte *)((longlong)param_1 + 0x43) * 8 + 0x2a0))();
  }
  else if (uVar2 == 2) {
    local_res8[0] = (**(code **)((ulonglong)*(byte *)((longlong)param_1 + 0x43) * 8 + 800))();
  }
  else if (*(byte *)((longlong)param_1 + 0x4f) == 0) {
    local_res8[0] = 0;
    FUN_00006dbc(*(longlong *)(*param_1 + 8),*(uint *)(param_1 + 4),local_res8);
  }
  else {
    *(uint *)(param_1 + 5) = (uint)*(byte *)((longlong)param_1 + 0x4f);
    local_res8[0] = FUN_0000c2c8((longlong)param_1);
  }
  return local_res8[0];
}

