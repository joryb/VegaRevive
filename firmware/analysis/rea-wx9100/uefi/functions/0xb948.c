// rea decompile_all
// name: FUN_0000b948
// address: 0xb948
// body: available
// range: 0xb948-0xbb90 inclusive
// non_contiguous: false
// provider: Ghidra 12.2 (ghidra)
// analysis_profile: b722ba9b533187cab24b8570d037a38800b27dcb998dd0477927ae67009e267f
// limitations: The session serves operations only after Ghidra reports default auto-analysis complete; incomplete analysis does not expose partial results.; Ghidra Program checkpoint mode is disabled: closing discards metadata edits; original executable bytes are unchanged. For stock ELF/PE/Mach-O on Linux/macOS, set REA_GHIDRA_CHECKPOINT_DIR to a private absolute directory before starting REA (restart MCP after changing its startup environment).; Cancelling an active Ghidra request terminates its ephemeral database and discards session annotations. The selected target remains open; the next provider query imports the original artifact again.; Default-space addresses use lowercase 0x-prefixed hexadecimal; other address spaces use <percent-encoded-space>:0x<hex>.; This session uses Ghidra 12.2. The bridge is verified against 12.1.4; other 12.x (>=12.1) builds are accepted and the observed version is reported.; Pseudocode is Ghidra decompiler output, not original source and not text-equivalent to Hopper output.; External functions and functions without an analyzable body return null; other decompiler failures remain explicit.
// pseudocode: provider-specific; not original source


int FUN_0000b948(longlong *param_1,byte param_2)

{
  byte bVar1;
  longlong lVar2;
  longlong *plVar3;
  ulonglong uVar4;
  longlong *local_68;
  longlong *local_60;
  undefined4 local_44;
  undefined2 local_3c;
  longlong local_36;
  longlong local_2e;
  byte local_26;
  byte local_25;
  undefined1 local_24;
  byte local_23;
  ushort local_22;
  byte local_1f;
  int local_1e;
  undefined1 local_19;
  undefined1 auStack_18 [8];
  byte local_10;
  
  local_2e = param_1[2];
  uVar4 = (ulonglong)param_2;
  local_36 = (ulonglong)
             *(ushort *)
              ((ulonglong)*(ushort *)((ulonglong)*(ushort *)(local_2e + 0x48) + 0x20 + local_2e) +
               local_2e + 0x32) + 4 + local_2e;
  local_2e = (ulonglong)*(ushort *)((ulonglong)*(ushort *)(local_2e + 0x48) + 0x1e + local_2e) + 4 +
             local_2e;
  if (*(short *)(local_2e + uVar4 * 2) == 0) {
    return 0;
  }
  local_19 = 0;
  local_22 = local_22 & 63999;
  local_3c = 0;
  local_1e = 1;
  local_44 = 0;
  plVar3 = (longlong *)0x0;
  local_68 = param_1;
  local_1f = param_2;
  do {
    if (local_1e == 1) {
      if (*(short *)(local_2e + uVar4 * 2) == 0) {
        local_1e = 0x83;
        goto LAB_0000ba68;
      }
      local_60 = (longlong *)
                 FUN_0000e2ec(4,(ulonglong)
                                (byte)*(undefined2 *)
                                       ((ulonglong)*(ushort *)(local_2e + uVar4 * 2) + 4 +
                                       param_1[2]) + 0x20);
      if (local_60 == (longlong *)0x0) {
        return 0x87;
      }
      local_60[2] = (longlong)(local_60 + 4);
      lVar2 = (ulonglong)*(ushort *)(local_2e + uVar4 * 2) + param_1[2];
      *local_60 = lVar2;
      local_60[1] = lVar2 + 6;
      local_60[3] = (longlong)plVar3;
      plVar3 = local_60;
    }
    else {
LAB_0000ba68:
      if (0x10 < local_1e) {
        return local_1e;
      }
    }
    local_1e = 0;
    do {
      local_2e = local_60[1];
      if (*(byte *)local_60[1] == 0x5b) {
        local_1e = 0x10;
        plVar3 = (longlong *)local_60[3];
        (**(code **)(DAT_0000e8c8 + 0x48))();
        local_60 = plVar3;
        if (plVar3 != (longlong *)0x0) {
          *local_68 = *local_68 + (ulonglong)(*(ushort *)(*plVar3 + 4) >> 10 & 0x1f) * -4;
        }
      }
      else {
        bVar1 = *(byte *)local_60[1];
        local_10 = 0;
        do {
          auStack_18[local_10] = *(undefined1 *)((ulonglong)local_10 + local_60[1]);
          local_10 = local_10 + 1;
        } while (local_10 < 8);
        uVar4 = (ulonglong)bVar1;
        local_60[1] = local_60[1] + (ulonglong)*(byte *)(uVar4 * 10 + 0x509);
        local_23 = *(byte *)(local_2e + 1) & 7;
        local_25 = *(byte *)(local_2e + 1) >> 3 & 7;
        local_26 = *(byte *)(local_2e + 1) >> 6;
        local_24 = *(undefined1 *)(uVar4 * 10 + 0x508);
        (**(code **)(uVar4 * 10 + 0x500))(&local_68);
      }
    } while (local_1e < 1);
    if (plVar3 == (longlong *)0x0) {
      if (local_1e == 0x10) {
        return 0;
      }
      return local_1e;
    }
    uVar4 = (ulonglong)local_1f;
  } while( true );
}

