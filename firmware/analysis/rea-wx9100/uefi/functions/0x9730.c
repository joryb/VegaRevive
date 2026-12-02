// rea decompile_all
// name: FUN_00009730
// address: 0x9730
// body: available
// range: 0x9730-0x9874 inclusive
// non_contiguous: false
// provider: Ghidra 12.2 (ghidra)
// analysis_profile: b722ba9b533187cab24b8570d037a38800b27dcb998dd0477927ae67009e267f
// limitations: The session serves operations only after Ghidra reports default auto-analysis complete; incomplete analysis does not expose partial results.; Ghidra Program checkpoint mode is disabled: closing discards metadata edits; original executable bytes are unchanged. For stock ELF/PE/Mach-O on Linux/macOS, set REA_GHIDRA_CHECKPOINT_DIR to a private absolute directory before starting REA (restart MCP after changing its startup environment).; Cancelling an active Ghidra request terminates its ephemeral database and discards session annotations. The selected target remains open; the next provider query imports the original artifact again.; Default-space addresses use lowercase 0x-prefixed hexadecimal; other address spaces use <percent-encoded-space>:0x<hex>.; This session uses Ghidra 12.2. The bridge is verified against 12.1.4; other 12.x (>=12.1) builds are accepted and the observed version is reported.; Pseudocode is Ghidra decompiler output, not original source and not text-equivalent to Hopper output.; External functions and functions without an analyzable body return null; other decompiler failures remain explicit.
// pseudocode: provider-specific; not original source


void FUN_00009730(char param_1,longlong param_2)

{
  short sVar1;
  undefined8 uVar2;
  longlong lVar3;
  undefined8 uVar4;
  char cVar5;
  byte bVar6;
  char cVar7;
  char local_18;
  undefined8 local_17;
  undefined4 local_f;
  undefined2 local_b;
  undefined1 local_9;
  
  sVar1 = *(short *)(param_2 + 0x14);
  local_18 = '\0';
  cVar7 = 'L';
  local_17 = 0;
  local_f = 0;
  local_b = 0;
  local_9 = 0;
  lVar3 = FUN_00007d78(0x4c);
  if (5 < *(byte *)(lVar3 + 3)) {
    cVar7 = cVar7 + -0x4b;
    if ((param_1 == '\x05') || (param_1 == '\x06')) {
      if (*(short *)(param_2 + 0x16) != 0) {
        FUN_0000968c(param_1,param_2);
        return;
      }
      if (*(char *)(param_2 + 0xc) == '\x14') {
        if (param_1 == '\x05') {
          cVar5 = cVar7;
        }
        else {
          cVar5 = '\0';
        }
        FUN_000098e0(cVar5,param_2);
      }
    }
    uVar4 = FUN_00009878(sVar1);
    uVar2 = local_17;
    local_18 = (char)uVar4;
    if (local_18 != -1) {
      local_17 = CONCAT71(local_17._1_7_,param_1);
      if (param_1 == cVar7) {
        bVar6 = *(byte *)(param_2 + 0x33c);
        local_17._0_2_ = CONCAT11(*(undefined1 *)(param_2 + 0x340),param_1);
        local_17 = CONCAT17(*(undefined1 *)(param_2 + 0x343),
                            CONCAT52(CONCAT41(*(undefined4 *)(param_2 + 0x350),
                                              *(undefined1 *)(param_2 + 0x341)),(undefined2)local_17
                                    ));
        if (bVar6 == 3) {
          bVar6 = 0;
        }
        else if ((bVar6 < 9) || (0xe < bVar6)) {
          bVar6 = 0xff;
        }
        else {
          bVar6 = bVar6 - 8;
        }
        local_f = CONCAT31(CONCAT21(local_f._2_2_,*(undefined1 *)(param_2 + 0xc)),
                           cVar7 << (bVar6 & 0x1f));
      }
      else if (param_1 == '\v') {
        local_17._7_1_ = SUB81(uVar2,7);
        local_17._0_7_ = CONCAT43(*(undefined4 *)(param_2 + 0x350),(undefined3)local_17);
        local_f._0_2_ = CONCAT11(*(undefined1 *)(param_2 + 0xc),(undefined1)local_f);
        local_17._0_2_ = CONCAT11(*(undefined1 *)(param_2 + 0x35c),0xb);
      }
      FUN_00007dac((longlong)&local_18,0x4c);
    }
  }
  return;
}

