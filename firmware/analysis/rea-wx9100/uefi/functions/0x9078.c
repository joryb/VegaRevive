// rea decompile_all
// name: FUN_00009078
// address: 0x9078
// body: available
// range: 0x9078-0x92a8 inclusive
// non_contiguous: false
// provider: Ghidra 12.2 (ghidra)
// analysis_profile: b722ba9b533187cab24b8570d037a38800b27dcb998dd0477927ae67009e267f
// limitations: The session serves operations only after Ghidra reports default auto-analysis complete; incomplete analysis does not expose partial results.; Ghidra Program checkpoint mode is disabled: closing discards metadata edits; original executable bytes are unchanged. For stock ELF/PE/Mach-O on Linux/macOS, set REA_GHIDRA_CHECKPOINT_DIR to a private absolute directory before starting REA (restart MCP after changing its startup environment).; Cancelling an active Ghidra request terminates its ephemeral database and discards session annotations. The selected target remains open; the next provider query imports the original artifact again.; Default-space addresses use lowercase 0x-prefixed hexadecimal; other address spaces use <percent-encoded-space>:0x<hex>.; This session uses Ghidra 12.2. The bridge is verified against 12.1.4; other 12.x (>=12.1) builds are accepted and the observed version is reported.; Pseudocode is Ghidra decompiler output, not original source and not text-equivalent to Hopper output.; External functions and functions without an analyzable body return null; other decompiler failures remain explicit.
// pseudocode: provider-specific; not original source


longlong FUN_00009078(longlong param_1,undefined8 param_2)

{
  longlong *plVar1;
  uint uVar2;
  ushort uVar3;
  uint uVar4;
  int iVar5;
  undefined8 uVar6;
  longlong lVar7;
  uint local_res8 [2];
  
  *(code **)(param_1 + 0x28) = FUN_000087d0;
  *(code **)(param_1 + 0x30) = FUN_000088b0;
  *(code **)(param_1 + 0x38) = FUN_00008b0c;
  uVar2 = *(uint *)(param_1 + 0x11c);
  if (uVar2 == 0) {
    uVar3 = FUN_000043d4(0);
    *(uint *)(param_1 + 0x114) = (uint)uVar3;
    if (uVar3 != 0) {
      uVar2 = *(uint *)(param_1 + 0x118);
      do {
        if ((*(uint *)(param_1 + 0x114) & uVar2) != 0) break;
        uVar3 = FUN_000043d4(*(short *)(param_1 + 0x114));
        *(uint *)(param_1 + 0x114) = (uint)uVar3;
      } while (uVar3 != 0);
    }
  }
  else {
    uVar4 = *(uint *)(param_1 + 0x118) & uVar2;
    *(uint *)(param_1 + 0x114) = uVar4;
    if (uVar4 == uVar2) {
      uVar6 = FUN_00003968((ushort)uVar4);
      *(uint *)(param_1 + 0x114) = (uint)uVar6 & 0xffff;
    }
    if (*(int *)(param_1 + 0x114) != *(int *)(param_1 + 0x11c)) {
      *(undefined4 *)(param_1 + 0x114) = 0;
    }
  }
  FUN_000083a0(*(ushort *)(param_1 + 0x114));
  if (*(int *)(param_1 + 0x114) != 0) {
    iVar5 = FUN_0000bd10(param_1,CONCAT71((int7)((ulonglong)param_2 >> 8),2),
                         *(ushort *)(param_1 + 0x114));
    *(int *)(param_1 + 0x98) = iVar5;
    if (iVar5 == 0) {
      return -0x7ffffffffffffffd;
    }
    if (*(longlong *)(param_1 + 0x40) == 0) {
      lVar7 = (**(code **)(DAT_0000e8c8 + 0x40))(4,0x28,param_1 + 0x40);
      if (lVar7 < 0) {
        return lVar7;
      }
      if (*(longlong *)(param_1 + 0x40) != 0) {
        (**(code **)(DAT_0000e8c8 + 0x168))(*(longlong *)(param_1 + 0x40),0x28,0);
      }
      lVar7 = (**(code **)(DAT_0000e8c8 + 0x40))(4,0x24,*(longlong *)(param_1 + 0x40) + 8);
      if (lVar7 < 0) {
        return lVar7;
      }
      lVar7 = *(longlong *)(*(longlong *)(param_1 + 0x40) + 8);
      if (lVar7 != 0) {
        (**(code **)(DAT_0000e8c8 + 0x168))(lVar7,0x24,0);
      }
      *(undefined8 *)(*(longlong *)(param_1 + 0x40) + 0x10) = 0x24;
      **(undefined4 **)(*(longlong *)(param_1 + 0x40) + 8) = 0;
      *(undefined4 *)(*(longlong *)(param_1 + 0x40) + 4) = 0xffffffff;
      *(undefined4 *)(param_1 + 0x9c) = 0xffffffff;
      *(undefined4 *)(param_1 + 0xd4) = 0x20;
      *(undefined8 *)(*(longlong *)(param_1 + 0x40) + 0x18) = *(undefined8 *)(param_1 + 0xf0);
      if (*(longlong *)(*(longlong *)(param_1 + 0x40) + 0x18) != 0) {
        local_res8[0] = 1;
        FUN_00007dac((longlong)local_res8,6);
        *(ulonglong *)(*(longlong *)(param_1 + 0x40) + 0x20) = (ulonglong)local_res8[0];
        plVar1 = (longlong *)(*(longlong *)(param_1 + 0x40) + 0x20);
        *plVar1 = *plVar1 << 0x14;
      }
    }
    **(undefined4 **)(param_1 + 0x40) = *(undefined4 *)(param_1 + 0x98);
  }
  return 0;
}

