// rea decompile_all
// name: FUN_0000489c
// address: 0x489c
// body: available
// range: 0x489c-0x4acc inclusive
// non_contiguous: false
// provider: Ghidra 12.2 (ghidra)
// analysis_profile: b722ba9b533187cab24b8570d037a38800b27dcb998dd0477927ae67009e267f
// limitations: The session serves operations only after Ghidra reports default auto-analysis complete; incomplete analysis does not expose partial results.; Ghidra Program checkpoint mode is disabled: closing discards metadata edits; original executable bytes are unchanged. For stock ELF/PE/Mach-O on Linux/macOS, set REA_GHIDRA_CHECKPOINT_DIR to a private absolute directory before starting REA (restart MCP after changing its startup environment).; Cancelling an active Ghidra request terminates its ephemeral database and discards session annotations. The selected target remains open; the next provider query imports the original artifact again.; Default-space addresses use lowercase 0x-prefixed hexadecimal; other address spaces use <percent-encoded-space>:0x<hex>.; This session uses Ghidra 12.2. The bridge is verified against 12.1.4; other 12.x (>=12.1) builds are accepted and the observed version is reported.; Pseudocode is Ghidra decompiler output, not original source and not text-equivalent to Hopper output.; External functions and functions without an analyzable body return null; other decompiler failures remain explicit.
// pseudocode: provider-specific; not original source


longlong FUN_0000489c(longlong param_1,longlong param_2,longlong param_3,int param_4,char *param_5,
                     undefined8 *param_6,undefined8 *param_7,undefined8 *param_8)

{
  char cVar1;
  longlong *plVar2;
  longlong lVar3;
  char cVar4;
  byte bVar5;
  ulonglong uVar6;
  char *pcVar7;
  ulonglong uVar8;
  char *pcVar9;
  char *pcVar10;
  
  if ((((param_5 == (char *)0x0) || (param_6 == (undefined8 *)0x0)) ||
      (param_8 == (undefined8 *)0x0)) || ((param_2 == 0 || (param_7 == (undefined8 *)0x0)))) {
    return -0x7ffffffffffffffe;
  }
  pcVar7 = *(char **)(param_1 + 8);
  do {
    cVar1 = *pcVar7;
    if (cVar1 == '\0') {
      return -0x7ffffffffffffffd;
    }
    uVar8 = 0;
    if (cVar1 != '\0') {
      cVar4 = cVar1;
      do {
        if (cVar4 == ';') break;
        uVar8 = uVar8 + 1;
        cVar4 = pcVar7[uVar8];
      } while (cVar4 != '\0');
    }
    uVar6 = uVar8;
    pcVar9 = param_5;
    pcVar10 = pcVar7;
    if (uVar8 == 0) {
LAB_00004955:
      if (param_5[uVar8] == '\0') {
        *param_6 = 0;
        *param_7 = 0;
        if (DAT_0000e7f8 == 0) {
          return -0x7ffffffffffffffd;
        }
        if (param_3 == 0) {
          return -0x7ffffffffffffffd;
        }
        bVar5 = 0;
        plVar2 = (longlong *)(DAT_0000e7e8 + 0x188);
        if (*(byte *)(DAT_0000e7e8 + 0x10e) == 0) goto LAB_000049cc;
        break;
      }
    }
    else {
      for (; ((cVar1 != '\0' && (cVar1 == *pcVar9)) && (1 < uVar6)); uVar6 = uVar6 - 1) {
        cVar1 = pcVar10[1];
        pcVar9 = pcVar9 + 1;
        pcVar10 = pcVar10 + 1;
      }
      if (*pcVar10 == *pcVar9) goto LAB_00004955;
    }
    pcVar7 = pcVar7 + uVar8;
    cVar1 = *pcVar7;
    if (cVar1 == '\0') {
      return -0x7ffffffffffffffd;
    }
    do {
      if (cVar1 != ';') break;
      pcVar7 = pcVar7 + 1;
      cVar1 = *pcVar7;
    } while (cVar1 != '\0');
  } while( true );
  while( true ) {
    bVar5 = bVar5 + 1;
    plVar2 = plVar2 + 0x13;
    if (*(byte *)(DAT_0000e7e8 + 0x10e) <= bVar5) break;
    if (*plVar2 == param_3) goto LAB_000049ce;
  }
LAB_000049cc:
  plVar2 = (longlong *)0x0;
LAB_000049ce:
  if (((plVar2 != (longlong *)0x0) && (*(short *)((longlong)plVar2 + 0x74) == 2)) &&
     (plVar2[9] != 0)) {
    *param_6 = 0xbd8;
    if (param_4 == 2) {
      pcVar7 = FUN_00004298(2);
      if (pcVar7 != (char *)0x0) {
        FUN_00009730('\x05',(longlong)pcVar7);
      }
      lVar3 = DAT_0000e8c8;
      *param_7 = 0x22;
      lVar3 = (**(code **)(lVar3 + 0x40))(4,0x22,param_8);
      if (lVar3 < 0) {
        return lVar3;
      }
      (**(code **)(DAT_0000e8c8 + 0x160))(*param_8,L"LCD BIST Started",*param_7);
      return -0x7ffffffffffffffa;
    }
    if (param_4 == 3) {
      pcVar7 = FUN_00004298(2);
      if (pcVar7 != (char *)0x0) {
        FUN_00009730('\x06',(longlong)pcVar7);
      }
      lVar3 = DAT_0000e8c8;
      *param_7 = 0x26;
      lVar3 = (**(code **)(lVar3 + 0x40))(4,0x26,param_8);
      if (lVar3 < 0) {
        return lVar3;
      }
      (**(code **)(DAT_0000e8c8 + 0x160))(*param_8,L"LCD BIST Completed",*param_7);
      return 0;
    }
  }
  return -0x7ffffffffffffffd;
}

