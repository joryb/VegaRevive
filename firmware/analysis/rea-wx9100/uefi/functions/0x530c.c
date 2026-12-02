// rea decompile_all
// name: FUN_0000530c
// address: 0x530c
// body: available
// range: 0x530c-0x53a5 inclusive
// non_contiguous: false
// provider: Ghidra 12.2 (ghidra)
// analysis_profile: b722ba9b533187cab24b8570d037a38800b27dcb998dd0477927ae67009e267f
// limitations: The session serves operations only after Ghidra reports default auto-analysis complete; incomplete analysis does not expose partial results.; Ghidra Program checkpoint mode is disabled: closing discards metadata edits; original executable bytes are unchanged. For stock ELF/PE/Mach-O on Linux/macOS, set REA_GHIDRA_CHECKPOINT_DIR to a private absolute directory before starting REA (restart MCP after changing its startup environment).; Cancelling an active Ghidra request terminates its ephemeral database and discards session annotations. The selected target remains open; the next provider query imports the original artifact again.; Default-space addresses use lowercase 0x-prefixed hexadecimal; other address spaces use <percent-encoded-space>:0x<hex>.; This session uses Ghidra 12.2. The bridge is verified against 12.1.4; other 12.x (>=12.1) builds are accepted and the observed version is reported.; Pseudocode is Ghidra decompiler output, not original source and not text-equivalent to Hopper output.; External functions and functions without an analyzable body return null; other decompiler failures remain explicit.
// pseudocode: provider-specific; not original source


undefined8 FUN_0000530c(longlong param_1,undefined1 *param_2,char param_3)

{
  undefined1 uVar1;
  ushort uVar2;
  uint uVar3;
  longlong lVar4;
  undefined1 *puVar5;
  
  if (param_2 != (undefined1 *)0x0) {
    if (param_3 == '\0') {
      uVar2 = *(ushort *)(param_1 + 0x148);
    }
    else {
      uVar2 = *(ushort *)(param_1 + 0xc) & 0xff;
      if (((uVar2 == 0x14) || (uVar2 == 0xe)) &&
         ((lVar4 = FUN_00007d44(4), *(byte *)(lVar4 + 2) < 3 ||
          (uVar3 = FUN_000075c0(0), (uVar3 & 0xfff) == 0)))) {
        FUN_00009730('\a',param_1);
      }
      uVar2 = FUN_00005474(param_1);
    }
    if ((uVar2 & 4) != 0) {
      puVar5 = (undefined1 *)(param_1 + 0x28);
      lVar4 = 0x80;
      do {
        uVar1 = *puVar5;
        puVar5 = puVar5 + 1;
        *param_2 = uVar1;
        param_2 = param_2 + 1;
        lVar4 = lVar4 + -1;
      } while (lVar4 != 0);
      return 0x80;
    }
  }
  return 0;
}

