// rea decompile_all
// name: FUN_00001e24
// address: 0x1e24
// body: available
// range: 0x1e24-0x1f5a inclusive
// non_contiguous: false
// provider: Ghidra 12.2 (ghidra)
// analysis_profile: b722ba9b533187cab24b8570d037a38800b27dcb998dd0477927ae67009e267f
// limitations: The session serves operations only after Ghidra reports default auto-analysis complete; incomplete analysis does not expose partial results.; Ghidra Program checkpoint mode is disabled: closing discards metadata edits; original executable bytes are unchanged. For stock ELF/PE/Mach-O on Linux/macOS, set REA_GHIDRA_CHECKPOINT_DIR to a private absolute directory before starting REA (restart MCP after changing its startup environment).; Cancelling an active Ghidra request terminates its ephemeral database and discards session annotations. The selected target remains open; the next provider query imports the original artifact again.; Default-space addresses use lowercase 0x-prefixed hexadecimal; other address spaces use <percent-encoded-space>:0x<hex>.; This session uses Ghidra 12.2. The bridge is verified against 12.1.4; other 12.x (>=12.1) builds are accepted and the observed version is reported.; Pseudocode is Ghidra decompiler output, not original source and not text-equivalent to Hopper output.; External functions and functions without an analyzable body return null; other decompiler failures remain explicit.
// pseudocode: provider-specific; not original source


undefined8 FUN_00001e24(longlong param_1,longlong param_2,ulonglong param_3,longlong param_4)

{
  longlong lVar1;
  longlong lVar2;
  longlong *plVar3;
  byte bVar4;
  ulonglong uVar5;
  
  lVar2 = DAT_0000e7e8;
  if ((DAT_0000e7f8 == 0) || (FUN_00005234(8), *(longlong *)(lVar2 + 8) != param_2)) {
    return 0x8000000000000003;
  }
  if (param_3 == 0) {
    FUN_00002860(lVar2,0);
    *(undefined4 *)(lVar2 + 0x114) = 0;
    FUN_00002050(param_1,lVar2);
    FUN_000092ac(lVar2);
    FUN_00001f5c(param_1,lVar2);
    return 0;
  }
  uVar5 = 0;
  if (param_3 != 0) {
    do {
      lVar1 = *(longlong *)(param_4 + uVar5 * 8);
      if (lVar1 == *(longlong *)(lVar2 + 0x120)) {
        FUN_00002860(lVar2,0);
        *(undefined4 *)(lVar2 + 0x114) = 0;
        *(undefined4 *)(lVar2 + 0x118) = 0;
      }
      else {
        plVar3 = (longlong *)(lVar2 + 0x188);
        bVar4 = 0;
        if (*(char *)(lVar2 + 0x10e) != '\0') {
          do {
            if (*plVar3 == lVar1) goto LAB_00001f00;
            bVar4 = bVar4 + 1;
            plVar3 = plVar3 + 0x13;
          } while (bVar4 < *(byte *)(lVar2 + 0x10e));
        }
        plVar3 = (longlong *)0x0;
LAB_00001f00:
        if (plVar3 != (longlong *)0x0) {
          *(uint *)(lVar2 + 0x114) =
               *(uint *)(lVar2 + 0x114) & ~(uint)*(ushort *)((longlong)plVar3 + 0x74);
          *(uint *)(lVar2 + 0x118) =
               *(uint *)(lVar2 + 0x118) & ~(uint)*(ushort *)((longlong)plVar3 + 0x74);
          *(undefined1 *)((longlong)plVar3 + 0x71) = 0;
        }
      }
      uVar5 = uVar5 + 1;
    } while (uVar5 < param_3);
  }
  FUN_00002050(param_1,lVar2);
  return 0;
}

