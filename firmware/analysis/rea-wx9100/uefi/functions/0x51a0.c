// rea decompile_all
// name: FUN_000051a0
// address: 0x51a0
// body: available
// range: 0x51a0-0x5231 inclusive
// non_contiguous: false
// provider: Ghidra 12.2 (ghidra)
// analysis_profile: b722ba9b533187cab24b8570d037a38800b27dcb998dd0477927ae67009e267f
// limitations: The session serves operations only after Ghidra reports default auto-analysis complete; incomplete analysis does not expose partial results.; Ghidra Program checkpoint mode is disabled: closing discards metadata edits; original executable bytes are unchanged. For stock ELF/PE/Mach-O on Linux/macOS, set REA_GHIDRA_CHECKPOINT_DIR to a private absolute directory before starting REA (restart MCP after changing its startup environment).; Cancelling an active Ghidra request terminates its ephemeral database and discards session annotations. The selected target remains open; the next provider query imports the original artifact again.; Default-space addresses use lowercase 0x-prefixed hexadecimal; other address spaces use <percent-encoded-space>:0x<hex>.; This session uses Ghidra 12.2. The bridge is verified against 12.1.4; other 12.x (>=12.1) builds are accepted and the observed version is reported.; Pseudocode is Ghidra decompiler output, not original source and not text-equivalent to Hopper output.; External functions and functions without an analyzable body return null; other decompiler failures remain explicit.
// pseudocode: provider-specific; not original source


ulonglong FUN_000051a0(ushort param_1,short param_2,ushort param_3)

{
  undefined1 *puVar1;
  undefined7 uVar2;
  char local_res10 [8];
  char local_res20 [8];
  char local_18;
  char local_17 [15];
  
  puVar1 = (undefined1 *)register0x00000020;
  if ((param_2 == 0x1002) &&
     (puVar1 = (undefined1 *)FUN_0000875c(param_1,local_res20,local_res10), (char)puVar1 != '\0')) {
    if ((param_3 == 0) || (param_3 == 0x1002)) {
LAB_0000521c:
      return CONCAT71((int7)((ulonglong)puVar1 >> 8),1);
    }
    puVar1 = (undefined1 *)FUN_0000875c(param_1,local_res20,local_17);
    if (((char)puVar1 != '\0') &&
       (puVar1 = (undefined1 *)FUN_0000875c(param_3,local_res10,&local_18), (char)puVar1 != '\0')) {
      uVar2 = (undefined7)((ulonglong)puVar1 >> 8);
      puVar1 = (undefined1 *)CONCAT71(uVar2,local_res10[0]);
      if ((local_res20[0] == local_res10[0]) &&
         (puVar1 = (undefined1 *)CONCAT71(uVar2,local_18), local_17[0] == local_18))
      goto LAB_0000521c;
    }
  }
  return (ulonglong)puVar1 & 0xffffffffffffff00;
}

