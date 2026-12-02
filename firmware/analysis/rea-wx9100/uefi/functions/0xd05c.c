// rea decompile_all
// name: FUN_0000d05c
// address: 0xd05c
// body: available
// range: 0xd05c-0xd0fb inclusive
// non_contiguous: false
// provider: Ghidra 12.2 (ghidra)
// analysis_profile: b722ba9b533187cab24b8570d037a38800b27dcb998dd0477927ae67009e267f
// limitations: The session serves operations only after Ghidra reports default auto-analysis complete; incomplete analysis does not expose partial results.; Ghidra Program checkpoint mode is disabled: closing discards metadata edits; original executable bytes are unchanged. For stock ELF/PE/Mach-O on Linux/macOS, set REA_GHIDRA_CHECKPOINT_DIR to a private absolute directory before starting REA (restart MCP after changing its startup environment).; Cancelling an active Ghidra request terminates its ephemeral database and discards session annotations. The selected target remains open; the next provider query imports the original artifact again.; Default-space addresses use lowercase 0x-prefixed hexadecimal; other address spaces use <percent-encoded-space>:0x<hex>.; This session uses Ghidra 12.2. The bridge is verified against 12.1.4; other 12.x (>=12.1) builds are accepted and the observed version is reported.; Pseudocode is Ghidra decompiler output, not original source and not text-equivalent to Hopper output.; External functions and functions without an analyzable body return null; other decompiler failures remain explicit.
// pseudocode: provider-specific; not original source


void FUN_0000d05c(longlong param_1)

{
  longlong *plVar1;
  short sVar2;
  undefined4 uVar3;
  
  FUN_0000cff4(param_1);
  sVar2 = **(short **)(*(longlong *)(param_1 + 8) + 8);
  do {
    if (sVar2 == 0x5a5a) {
      plVar1 = (longlong *)(*(longlong *)(param_1 + 8) + 8);
      *plVar1 = *plVar1 + 2;
      return;
    }
    if (**(char **)(*(longlong *)(param_1 + 8) + 8) == 'c') {
      plVar1 = (longlong *)(*(longlong *)(param_1 + 8) + 8);
      *plVar1 = *plVar1 + 1;
      uVar3 = (**(code **)((ulonglong)(*(byte *)(param_1 + 0x51) >> 3 & 7) * 8 + 0x360))(param_1);
      *(undefined1 *)(param_1 + 0x43) = 1;
      *(undefined4 *)(param_1 + 0x14) = uVar3;
      *(uint *)(param_1 + 0x20) = (uint)**(ushort **)(*(longlong *)(param_1 + 8) + 8);
      plVar1 = (longlong *)(*(longlong *)(param_1 + 8) + 8);
      *plVar1 = *plVar1 + 2;
      if (*(int *)(param_1 + 0x10) == *(int *)(param_1 + 0x14)) {
        (*(longlong **)(param_1 + 8))[1] =
             (ulonglong)*(uint *)(param_1 + 0x20) + **(longlong **)(param_1 + 8);
        return;
      }
    }
    sVar2 = **(short **)(*(longlong *)(param_1 + 8) + 8);
  } while( true );
}

