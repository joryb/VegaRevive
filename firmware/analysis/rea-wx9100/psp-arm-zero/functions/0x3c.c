// rea decompile_all
// name: FUN_0000003c
// address: 0x3c
// body: available
// range: 0x3c-0xef inclusive
// non_contiguous: false
// provider: Ghidra 12.2 (ghidra)
// analysis_profile: ede48433ae48e5c6fe9e44021a2e3517522163456a0e715e3d0fae7ad2caaaef
// limitations: The session serves operations only after Ghidra reports default auto-analysis complete; incomplete analysis does not expose partial results.; Ghidra Program checkpoint mode is disabled: closing discards metadata edits; original executable bytes are unchanged. For stock ELF/PE/Mach-O on Linux/macOS, set REA_GHIDRA_CHECKPOINT_DIR to a private absolute directory before starting REA (restart MCP after changing its startup environment).; Cancelling an active Ghidra request terminates its ephemeral database and discards session annotations. The selected target remains open; the next provider query imports the original artifact again.; Default-space addresses use lowercase 0x-prefixed hexadecimal; other address spaces use <percent-encoded-space>:0x<hex>.; Headerless raw-binary analysis uses the caller-supplied architecture and entry address; file offset 0 is mapped at that address. Headers are not discovered from file bytes.; Little-endian generic Ghidra languages are used for x86, x86_64, arm, arm64, and NMOS 6502; m68k uses the big-endian 68000 default language, which decodes the 68040 superset. Big-endian ARM, Thumb-only, Cortex-M, 65C02, 65816, separate 68020/68030/CPU32/ColdFire variants, and other processor variants are unsupported in this increment.; Static analysis does not emulate reset vectors, memory-mapped I/O, or firmware boot sequences.; This session uses Ghidra 12.2. The bridge is verified against 12.1.4; other 12.x (>=12.1) builds are accepted and the observed version is reported.; Pseudocode is Ghidra decompiler output, not original source and not text-equivalent to Hopper output.; External functions and functions without an analyzable body return null; other decompiler failures remain explicit.
// pseudocode: provider-specific; not original source


undefined4 FUN_0000003c(void)

{
  uint *puVar1;
  int iVar2;
  int iVar3;
  uint uVar4;
  
  puVar1 = DAT_000000f8;
  *DAT_000000f4 = DAT_000000f0;
  iVar2 = DAT_000000fc;
  *(undefined4 *)(DAT_000000fc + 0x9f4) = 0x1000;
  uVar4 = (*DAT_00000100 >> 2) + 1;
  *puVar1 = uVar4;
  iVar3 = *DAT_00000104;
  *(int *)(iVar2 + 0x9f8) = iVar3;
  *(uint *)(iVar2 + 0x9fc) = uVar4;
  *DAT_00000108 = 0;
  iVar2 = *DAT_0000010c;
  while( true ) {
    puVar1 = DAT_00000108;
    uVar4 = *DAT_00000108;
    if (*DAT_000000f8 <= uVar4) break;
    *(undefined4 *)(iVar2 + uVar4 * 4) = *(undefined4 *)(iVar3 + uVar4 * 4);
    *puVar1 = *puVar1 + 1;
  }
  *(undefined **)(DAT_000000fc + 0x9f4) = &DAT_00001001;
  *DAT_00000114 = DAT_00000110;
  (*(code *)*DAT_00000118)();
  return 0;
}

