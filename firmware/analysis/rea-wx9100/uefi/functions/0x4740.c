// rea decompile_all
// name: FUN_00004740
// address: 0x4740
// body: available
// range: 0x4740-0x4899 inclusive
// non_contiguous: false
// provider: Ghidra 12.2 (ghidra)
// analysis_profile: b722ba9b533187cab24b8570d037a38800b27dcb998dd0477927ae67009e267f
// limitations: The session serves operations only after Ghidra reports default auto-analysis complete; incomplete analysis does not expose partial results.; Ghidra Program checkpoint mode is disabled: closing discards metadata edits; original executable bytes are unchanged. For stock ELF/PE/Mach-O on Linux/macOS, set REA_GHIDRA_CHECKPOINT_DIR to a private absolute directory before starting REA (restart MCP after changing its startup environment).; Cancelling an active Ghidra request terminates its ephemeral database and discards session annotations. The selected target remains open; the next provider query imports the original artifact again.; Default-space addresses use lowercase 0x-prefixed hexadecimal; other address spaces use <percent-encoded-space>:0x<hex>.; This session uses Ghidra 12.2. The bridge is verified against 12.1.4; other 12.x (>=12.1) builds are accepted and the observed version is reported.; Pseudocode is Ghidra decompiler output, not original source and not text-equivalent to Hopper output.; External functions and functions without an analyzable body return null; other decompiler failures remain explicit.
// pseudocode: provider-specific; not original source


undefined8
FUN_00004740(undefined8 param_1,longlong param_2,longlong param_3,char *param_4,undefined8 *param_5)

{
  longlong *plVar1;
  short *psVar2;
  undefined8 uVar3;
  short *psVar4;
  byte bVar5;
  undefined **ppuVar6;
  
  if (param_2 != 0) {
    if ((DAT_0000e7f8 == 0) || (DAT_0000e7f8 != param_2)) {
      return 0x8000000000000003;
    }
    if (param_3 == 0) {
      psVar2 = (short *)(DAT_0000e7e8 + 0x94c);
      if (*psVar2 != 0) {
        psVar4 = &DAT_00000f50;
        for (; *psVar2 != 0; psVar2 = psVar2 + 1) {
          *psVar4 = *psVar2;
          psVar4 = psVar4 + 1;
        }
        *psVar4 = 0;
      }
      if (param_4 != (char *)0x0) {
        ppuVar6 = &PTR_DAT_00000af8;
        goto LAB_000047ec;
      }
    }
    else {
      plVar1 = (longlong *)(DAT_0000e7e8 + 0x188);
      bVar5 = 0;
      if (*(byte *)(DAT_0000e7e8 + 0x10e) != 0) {
        do {
          if (*plVar1 == param_3) goto LAB_000047b2;
          bVar5 = bVar5 + 1;
          plVar1 = plVar1 + 0x13;
        } while (bVar5 < *(byte *)(DAT_0000e7e8 + 0x10e));
      }
      plVar1 = (longlong *)0x0;
LAB_000047b2:
      if (plVar1 == (longlong *)0x0) {
        if (param_3 != *(longlong *)(DAT_0000e7e8 + 0x120)) {
          return 0x8000000000000003;
        }
        psVar2 = &DAT_00000f00;
        for (psVar4 = (short *)(DAT_0000e7e8 + 0x140); *psVar4 != 0; psVar4 = psVar4 + 1) {
          *psVar2 = *psVar4;
          psVar2 = psVar2 + 1;
        }
        *psVar2 = 0;
        if (param_4 != (char *)0x0) {
          ppuVar6 = &PTR_DAT_00000b18;
          goto LAB_000047ec;
        }
      }
      else {
        psVar2 = &DAT_00000ee0;
        for (plVar1 = plVar1 + 10; (short)*plVar1 != 0; plVar1 = (longlong *)((longlong)plVar1 + 2))
        {
          *psVar2 = (short)*plVar1;
          psVar2 = psVar2 + 1;
        }
        *psVar2 = 0;
        if (param_4 != (char *)0x0) {
          ppuVar6 = &PTR_DAT_00000b38;
LAB_000047ec:
          uVar3 = FUN_0000e5b4(param_4,"en",ppuVar6,param_5);
          return uVar3;
        }
      }
    }
  }
  return 0x8000000000000002;
}

