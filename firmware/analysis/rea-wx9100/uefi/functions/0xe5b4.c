// rea decompile_all
// name: FUN_0000e5b4
// address: 0xe5b4
// body: available
// range: 0xe5b4-0xe70e inclusive
// non_contiguous: false
// provider: Ghidra 12.2 (ghidra)
// analysis_profile: b722ba9b533187cab24b8570d037a38800b27dcb998dd0477927ae67009e267f
// limitations: The session serves operations only after Ghidra reports default auto-analysis complete; incomplete analysis does not expose partial results.; Ghidra Program checkpoint mode is disabled: closing discards metadata edits; original executable bytes are unchanged. For stock ELF/PE/Mach-O on Linux/macOS, set REA_GHIDRA_CHECKPOINT_DIR to a private absolute directory before starting REA (restart MCP after changing its startup environment).; Cancelling an active Ghidra request terminates its ephemeral database and discards session annotations. The selected target remains open; the next provider query imports the original artifact again.; Default-space addresses use lowercase 0x-prefixed hexadecimal; other address spaces use <percent-encoded-space>:0x<hex>.; This session uses Ghidra 12.2. The bridge is verified against 12.1.4; other 12.x (>=12.1) builds are accepted and the observed version is reported.; Pseudocode is Ghidra decompiler output, not original source and not text-equivalent to Hopper output.; External functions and functions without an analyzable body return null; other decompiler failures remain explicit.
// pseudocode: provider-specific; not original source


undefined8 FUN_0000e5b4(char *param_1,char *param_2,undefined8 *param_3,undefined8 *param_4)

{
  char cVar1;
  char cVar2;
  ulonglong uVar3;
  char *pcVar4;
  ulonglong uVar5;
  char *pcVar6;
  char *pcVar7;
  
  if (param_4 == (undefined8 *)0x0) {
    return 0x8000000000000002;
  }
  if ((param_2 != (char *)0x0) && (param_3 != (undefined8 *)0x0)) {
LAB_0000e66b:
    cVar1 = *param_2;
    if (cVar1 != '\0') {
      uVar5 = 0;
      if (cVar1 != '\0') {
        cVar2 = cVar1;
        do {
          if (cVar2 == ';') break;
          uVar5 = uVar5 + 1;
          cVar2 = param_2[uVar5];
        } while (cVar2 != '\0');
      }
      uVar3 = uVar5;
      pcVar4 = param_1;
      pcVar6 = param_2;
      if (uVar5 == 0) {
LAB_0000e64e:
        if (param_1[uVar5] == '\0') {
          do {
            pcVar4 = (char *)*param_3;
            if (pcVar4 == (char *)0x0) {
              return 0x8000000000000003;
            }
            cVar1 = *pcVar4;
LAB_0000e702:
            if (cVar1 != '\0') {
              uVar5 = 0;
              cVar2 = cVar1;
              while ((cVar2 != '\0' && (cVar2 != ';'))) {
                uVar5 = uVar5 + 1;
                cVar2 = pcVar4[uVar5];
              }
              uVar3 = uVar5;
              pcVar6 = param_1;
              pcVar7 = pcVar4;
              if (uVar5 == 0) {
LAB_0000e6ad:
                *param_4 = param_3[1];
                return 0;
              }
              for (; ((cVar1 != '\0' && (cVar1 == *pcVar6)) && (1 < uVar3)); uVar3 = uVar3 - 1) {
                pcVar7 = pcVar7 + 1;
                pcVar6 = pcVar6 + 1;
                cVar1 = *pcVar7;
              }
              if (*pcVar7 == *pcVar6) goto LAB_0000e6ad;
              pcVar4 = pcVar4 + uVar5;
              cVar1 = *pcVar4;
              if (cVar1 == '\0') goto LAB_0000e706;
              pcVar6 = pcVar4;
              cVar2 = cVar1;
              do {
                if (cVar2 != ';') break;
                pcVar6 = pcVar6 + 1;
                cVar2 = *pcVar6;
              } while (cVar2 != '\0');
              goto LAB_0000e702;
            }
LAB_0000e706:
            param_3 = param_3 + 2;
          } while( true );
        }
      }
      else {
        for (; ((cVar1 != '\0' && (cVar1 == *pcVar4)) && (1 < uVar3)); uVar3 = uVar3 - 1) {
          cVar1 = pcVar6[1];
          pcVar4 = pcVar4 + 1;
          pcVar6 = pcVar6 + 1;
        }
        if (*pcVar6 == *pcVar4) goto LAB_0000e64e;
      }
      param_2 = param_2 + uVar5;
      cVar1 = *param_2;
      if (cVar1 == '\0') {
        return 0x8000000000000003;
      }
      do {
        if (cVar1 != ';') break;
        param_2 = param_2 + 1;
        cVar1 = *param_2;
      } while (cVar1 != '\0');
      goto LAB_0000e66b;
    }
  }
  return 0x8000000000000003;
}

