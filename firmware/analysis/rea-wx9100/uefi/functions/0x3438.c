// rea decompile_all
// name: FUN_00003438
// address: 0x3438
// body: available
// range: 0x3438-0x3654 inclusive
// non_contiguous: false
// provider: Ghidra 12.2 (ghidra)
// analysis_profile: b722ba9b533187cab24b8570d037a38800b27dcb998dd0477927ae67009e267f
// limitations: The session serves operations only after Ghidra reports default auto-analysis complete; incomplete analysis does not expose partial results.; Ghidra Program checkpoint mode is disabled: closing discards metadata edits; original executable bytes are unchanged. For stock ELF/PE/Mach-O on Linux/macOS, set REA_GHIDRA_CHECKPOINT_DIR to a private absolute directory before starting REA (restart MCP after changing its startup environment).; Cancelling an active Ghidra request terminates its ephemeral database and discards session annotations. The selected target remains open; the next provider query imports the original artifact again.; Default-space addresses use lowercase 0x-prefixed hexadecimal; other address spaces use <percent-encoded-space>:0x<hex>.; This session uses Ghidra 12.2. The bridge is verified against 12.1.4; other 12.x (>=12.1) builds are accepted and the observed version is reported.; Pseudocode is Ghidra decompiler output, not original source and not text-equivalent to Hopper output.; External functions and functions without an analyzable body return null; other decompiler failures remain explicit.
// pseudocode: provider-specific; not original source


ulonglong FUN_00003438(longlong param_1,longlong param_2,undefined8 param_3)

{
  ulonglong uVar1;
  longlong lVar2;
  bool bVar3;
  longlong local_res10;
  longlong local_res20;
  undefined8 local_58;
  longlong *local_50;
  undefined8 *local_48;
  undefined4 local_40;
  undefined2 uStack_3c;
  undefined2 uStack_3a;
  undefined1 local_38;
  undefined1 uStack_37;
  undefined1 uStack_36;
  undefined1 uStack_35;
  undefined1 uStack_34;
  undefined1 uStack_33;
  undefined1 uStack_32;
  undefined1 uStack_31;
  undefined4 local_30;
  undefined2 local_2c;
  undefined2 local_2a;
  undefined1 local_28;
  undefined1 local_27;
  undefined1 local_26;
  undefined1 local_25;
  undefined1 local_24;
  undefined1 local_23;
  undefined1 local_22;
  undefined1 local_21;
  undefined4 local_20;
  undefined2 uStack_1c;
  undefined2 uStack_1a;
  undefined1 local_18;
  undefined1 uStack_17;
  undefined1 uStack_16;
  undefined1 uStack_15;
  undefined1 uStack_14;
  undefined1 uStack_13;
  undefined1 uStack_12;
  undefined1 uStack_11;
  
  local_20 = 0x642cd590;
  uStack_3c = 0x2ed8;
  uStack_3a = 0x447d;
  uStack_1a = 0x4c0a;
  uStack_1c = 0x8059;
  local_2a = 0x4c0a;
  local_30 = 0x642cd590;
  local_2c = 0x8059;
  local_40 = 0x18b95167;
  local_38 = 0xa6;
  uStack_37 = 0x5d;
  uStack_36 = 0xd0;
  uStack_35 = 0xe5;
  uStack_34 = 0xe6;
  uStack_33 = 0xf5;
  uStack_32 = 0xd9;
  uStack_31 = 0x89;
  local_28 = 0xa9;
  local_27 = 0x58;
  local_26 = 0xc5;
  local_25 = 0xec;
  local_24 = 7;
  local_23 = 0xd2;
  local_22 = 0x3c;
  local_21 = 0x4b;
  local_18 = 0xa9;
  uStack_17 = 0x58;
  uStack_16 = 0xc5;
  uStack_15 = 0xec;
  uStack_14 = 7;
  uStack_13 = 0xd2;
  uStack_12 = 0x3c;
  uStack_11 = 0x4b;
  local_res10 = param_2;
  uVar1 = (**(code **)(DAT_0000e8c8 + 0x140))(&local_30,0,&local_48);
  if (-1 < (longlong)uVar1) {
    bVar3 = local_res10 != 0;
    local_50 = (longlong *)&local_20;
    local_res20 = 0;
    uVar1 = (*(code *)*local_48)
                      (local_48,*(undefined8 *)(param_1 + 8),param_3,&local_res10,&local_50,
                       &local_58,&local_res20);
    if (-1 < (longlong)uVar1) {
      if (((*local_50 == CONCAT26(uStack_3a,CONCAT24(uStack_3c,local_40))) &&
          (local_50[1] ==
           CONCAT17(uStack_31,
                    CONCAT16(uStack_32,
                             CONCAT15(uStack_33,
                                      CONCAT14(uStack_34,
                                               CONCAT13(uStack_35,
                                                        CONCAT12(uStack_36,
                                                                 CONCAT11(uStack_37,local_38))))))))
          ) && (local_res20 == (ulonglong)(-(uint)bVar3 & 0x10) + 0x44)) {
        lVar2 = param_1 + 0x8b4;
        if (local_res10 != 0) {
          lVar2 = param_1 + 0x8f8;
        }
        (**(code **)(DAT_0000e8c8 + 0x160))(lVar2,local_58);
        uVar1 = (*(code *)local_48[1])
                          (local_48,*(undefined8 *)(param_1 + 8),param_3,&local_res10,local_50,
                           local_58,local_res20,0);
      }
      if (-1 < (longlong)uVar1) {
        return CONCAT71((int7)(uVar1 >> 8),1);
      }
    }
  }
  return uVar1 & 0xffffffffffffff00;
}

