// rea decompile_all
// name: FUN_0000cee8
// address: 0xcee8
// body: available
// range: 0xcee8-0xcf8c inclusive
// non_contiguous: false
// provider: Ghidra 12.2 (ghidra)
// analysis_profile: b722ba9b533187cab24b8570d037a38800b27dcb998dd0477927ae67009e267f
// limitations: The session serves operations only after Ghidra reports default auto-analysis complete; incomplete analysis does not expose partial results.; Ghidra Program checkpoint mode is disabled: closing discards metadata edits; original executable bytes are unchanged. For stock ELF/PE/Mach-O on Linux/macOS, set REA_GHIDRA_CHECKPOINT_DIR to a private absolute directory before starting REA (restart MCP after changing its startup environment).; Cancelling an active Ghidra request terminates its ephemeral database and discards session annotations. The selected target remains open; the next provider query imports the original artifact again.; Default-space addresses use lowercase 0x-prefixed hexadecimal; other address spaces use <percent-encoded-space>:0x<hex>.; This session uses Ghidra 12.2. The bridge is verified against 12.1.4; other 12.x (>=12.1) builds are accepted and the observed version is reported.; Pseudocode is Ghidra decompiler output, not original source and not text-equivalent to Hopper output.; External functions and functions without an analyzable body return null; other decompiler failures remain explicit.
// pseudocode: provider-specific; not original source


ulonglong FUN_0000cee8(longlong *param_1)

{
  longlong *plVar1;
  longlong lVar2;
  ushort uVar3;
  uint uVar4;
  undefined4 uVar5;
  undefined4 extraout_var;
  ulonglong uVar6;
  undefined4 extraout_var_00;
  undefined4 extraout_var_01;
  byte bVar7;
  int iVar8;
  uint uVar9;
  uint uVar10;
  undefined1 auStackX_1a [14];
  
  uVar10 = *(int *)((ulonglong)*(byte *)((longlong)param_1 + 0x43) * 4 + 0x470) <<
           (*(byte *)((ulonglong)*(byte *)((longlong)param_1 + 0x43) + 0x490) & 0x1f);
  uVar5 = (**(code **)((ulonglong)*(byte *)((longlong)param_1 + 0x44) * 8 + 0x3d0))(param_1);
  *(undefined1 *)((longlong)param_1 + 0x43) = 4;
  *(undefined4 *)((longlong)param_1 + 0x14) = uVar5;
  *(uint *)(param_1 + 4) = (uint)**(byte **)(param_1[1] + 8);
  plVar1 = (longlong *)(param_1[1] + 8);
  *plVar1 = *plVar1 + 1;
  uVar4 = *(uint *)((longlong)param_1 + 0x14);
  lVar2 = param_1[4];
  uVar9 = uVar4 & uVar10;
  *(uint *)((longlong)param_1 + 0x14) = uVar9;
  *(int *)(param_1 + 2) = (int)lVar2;
  *(uint *)(param_1 + 4) = ~uVar10 & uVar4;
  bVar7 = (byte)lVar2;
  if (*(byte *)(param_1 + 10) < 0x19) {
    uVar9 = uVar9 << (bVar7 & 0x1f);
  }
  else {
    uVar9 = uVar9 >> (bVar7 & 0x1f);
  }
  *(uint *)((longlong)param_1 + 0x14) = uVar9;
  *(uint *)((longlong)param_1 + 0x14) = uVar9 & uVar10 | *(uint *)(param_1 + 4);
  uVar6 = *(ulonglong *)((ulonglong)*(byte *)((longlong)param_1 + 0x44) * 8 + 0x3a0);
                    /* WARNING (jumptable): Sanity check requires truncation of jumptable */
                    /* WARNING: Could not find normalized switch variable to match jumptable */
  switch(*(byte *)((longlong)param_1 + 0x44)) {
  case 0:
    uVar4 = (uint)*(ushort *)((longlong)param_1 + 0x52) +
            (uint)*(ushort *)((longlong)param_1 + 0x2c);
    *(uint *)(param_1 + 4) = uVar4;
    uVar3 = *(ushort *)((longlong)param_1 + 0x46) >> 9 & 3;
    uVar6 = (ulonglong)uVar3;
    if (uVar3 == 0) {
      if (*(byte *)((longlong)param_1 + 0x4f) == 0) {
        if (uVar4 == 0) {
          *(int *)((longlong)param_1 + 0x14) = *(int *)((longlong)param_1 + 0x14) << 2;
        }
        uVar6 = FUN_00006f00(*(longlong *)(*param_1 + 8),uVar4,
                             (ulonglong)*(uint *)((longlong)param_1 + 0x14));
      }
      else {
        *(uint *)(param_1 + 5) = *(byte *)((longlong)param_1 + 0x4f) + 0x80;
        uVar5 = FUN_0000c2c8((longlong)param_1);
        uVar6 = CONCAT44(extraout_var,uVar5);
      }
    }
    else if (uVar3 == 1) {
      uVar6 = (**(code **)((ulonglong)(*(byte *)((longlong)param_1 + 0x51) >> 3 & 7) * 8 + 0x260))()
      ;
    }
    else if (uVar3 == 2) {
      uVar6 = (**(code **)((ulonglong)(*(byte *)((longlong)param_1 + 0x51) >> 3 & 7) * 8 + 0x2e0))()
      ;
    }
    return uVar6;
  case 1:
    uVar4 = *(uint *)((longlong)param_1 + 0x14);
    *(uint *)(*(longlong *)*param_1 + (ulonglong)*(byte *)((longlong)param_1 + 0x52) * 4) = uVar4;
    return (ulonglong)uVar4;
  case 2:
    break;
  case 3:
    iVar8 = (uint)*(byte *)((longlong)param_1 + 0x52) + (*(uint *)((longlong)param_1 + 0x24) >> 2);
    *(int *)(param_1 + 4) = iVar8;
    uVar6 = FUN_0000a3ec((short)iVar8 << 2,*(uint *)((longlong)param_1 + 0x14));
    return uVar6;
  case 4:
  case 5:
    *(uint *)(param_1 + 4) = (uint)*(byte *)((longlong)param_1 + 0x52);
    return (ulonglong)*(byte *)((longlong)param_1 + 0x52);
  case 6:
  case 0x12:
    *(uint *)(param_1 + 4) = (uint)**(ushort **)(param_1[1] + 8);
    plVar1 = (longlong *)(param_1[1] + 8);
    *plVar1 = *plVar1 + 2;
    *(uint *)(param_1 + 4) = (int)param_1[4] + (uint)*(ushort *)((longlong)param_1 + 0x2c);
    uVar3 = *(ushort *)((longlong)param_1 + 0x46) >> 9 & 3;
    if (uVar3 == 1) {
      uVar6 = (**(code **)((ulonglong)*(byte *)((longlong)param_1 + 0x43) * 8 + 0x2a0))();
    }
    else if (uVar3 == 2) {
      uVar6 = (**(code **)((ulonglong)*(byte *)((longlong)param_1 + 0x43) * 8 + 800))();
    }
    else if (*(byte *)((longlong)param_1 + 0x4f) == 0) {
      FUN_00006dbc(*(longlong *)(*param_1 + 8),*(uint *)(param_1 + 4),auStackX_1a + -0x12);
      uVar6 = 0;
    }
    else {
      *(uint *)(param_1 + 5) = (uint)*(byte *)((longlong)param_1 + 0x4f);
      uVar5 = FUN_0000c2c8((longlong)param_1);
      uVar6 = CONCAT44(extraout_var_00,uVar5);
    }
    return uVar6;
  case 7:
  case 0x13:
    *(uint *)(param_1 + 4) = (uint)**(byte **)(param_1[1] + 8);
    plVar1 = (longlong *)(param_1[1] + 8);
    *plVar1 = *plVar1 + 1;
    return (ulonglong)*(uint *)(*(longlong *)*param_1 + (ulonglong)*(uint *)(param_1 + 4) * 4);
  case 8:
  case 0x14:
    *(uint *)(param_1 + 4) = (uint)**(byte **)(param_1[1] + 8);
    plVar1 = (longlong *)(param_1[1] + 8);
    *plVar1 = *plVar1 + 1;
    uVar4 = *(uint *)(param_1 + 4);
    if (uVar4 < 0x40) {
      return (ulonglong)*(uint *)(*(longlong *)(param_1[1] + 0x10) + (ulonglong)uVar4 * 4);
    }
    if (uVar4 == 0x40) {
      return (ulonglong)*(uint *)(param_1 + 3);
    }
    if (uVar4 == 0x41) {
      return (ulonglong)*(uint *)((longlong)param_1 + 0x1c);
    }
    if (uVar4 == 0x42) {
      return (ulonglong)*(ushort *)((longlong)param_1 + 0x2e);
    }
    if (uVar4 == 0x44) {
      uVar4 = 1 << (*(byte *)((longlong)param_1 + 0x4e) & 0x1f);
    }
    else {
      if (uVar4 != 0x45) {
        if (uVar4 == 0x46) {
          return (ulonglong)*(uint *)((longlong)param_1 + 0x24);
        }
        if (uVar4 == 0x47) {
          return (ulonglong)*(ushort *)(param_1 + 6);
        }
        if (uVar4 == 0x48) {
          return (ulonglong)*(ushort *)((longlong)param_1 + 0x2c);
        }
        return 0;
      }
      uVar4 = ~(1 << (*(byte *)((longlong)param_1 + 0x4e) & 0x1f));
    }
    return (ulonglong)uVar4;
  case 9:
  case 0x15:
    *(uint *)(param_1 + 4) = (uint)**(byte **)(param_1[1] + 8);
    plVar1 = (longlong *)(param_1[1] + 8);
    *plVar1 = *plVar1 + 1;
    *(uint *)(param_1 + 4) = (int)param_1[4] + (*(uint *)((longlong)param_1 + 0x24) >> 2);
    uVar4 = FUN_0000a350((short)param_1[4] << 2);
    return CONCAT44(extraout_var_01,uVar4);
  case 10:
  case 0xb:
  case 0x18:
  case 0x19:
    *(uint *)(param_1 + 4) = (uint)**(byte **)(param_1[1] + 8);
    plVar1 = (longlong *)(param_1[1] + 8);
    *plVar1 = *plVar1 + 1;
    return 0;
  case 0xc:
    uVar6 = param_1[1];
    plVar1 = (longlong *)(uVar6 + 8);
    *plVar1 = *plVar1 + 2;
    return uVar6;
  default:
    uVar6 = param_1[1];
    plVar1 = (longlong *)(uVar6 + 8);
    *plVar1 = *plVar1 + 1;
    return uVar6;
  case 0x16:
    *(uint *)(param_1 + 4) = (uint)**(ushort **)(param_1[1] + 8);
    plVar1 = (longlong *)(param_1[1] + 8);
    *plVar1 = *plVar1 + 2;
    return (ulonglong)
           *(uint *)((ulonglong)*(ushort *)((longlong)param_1 + 0x2e) +
                     *(longlong *)(*param_1 + 0x10) + (ulonglong)*(uint *)(param_1 + 4));
  case 0x17:
    switch(*(byte *)((longlong)param_1 + 0x51) >> 3 & 7) {
    case 0:
      *(undefined1 *)((longlong)param_1 + 0x43) = 0;
      *(undefined4 *)(param_1 + 4) = **(undefined4 **)(param_1[1] + 8);
      plVar1 = (longlong *)(param_1[1] + 8);
      *plVar1 = *plVar1 + 4;
      return (ulonglong)*(uint *)(param_1 + 4);
    case 1:
    case 2:
    case 3:
      *(undefined1 *)((longlong)param_1 + 0x43) = 1;
      *(uint *)(param_1 + 4) = (uint)**(ushort **)(param_1[1] + 8);
      plVar1 = (longlong *)(param_1[1] + 8);
      *plVar1 = *plVar1 + 2;
      return (ulonglong)*(uint *)(param_1 + 4);
    default:
      *(undefined1 *)((longlong)param_1 + 0x43) = 4;
      *(uint *)(param_1 + 4) = (uint)**(byte **)(param_1[1] + 8);
      plVar1 = (longlong *)(param_1[1] + 8);
      *plVar1 = *plVar1 + 1;
      return (ulonglong)*(uint *)(param_1 + 4);
    }
  }
  bVar7 = *(byte *)((longlong)param_1 + 0x52);
  if (bVar7 < 0x40) {
    uVar4 = *(uint *)((longlong)param_1 + 0x14);
    *(uint *)(*(longlong *)(param_1[1] + 0x10) + (ulonglong)bVar7 * 4) = uVar4;
    return (ulonglong)uVar4;
  }
  if (bVar7 == 0x41) {
    *(uint *)((longlong)param_1 + 0x1c) = *(uint *)((longlong)param_1 + 0x14);
    return (ulonglong)*(uint *)((longlong)param_1 + 0x14);
  }
  if (bVar7 == 0x40) {
    *(uint *)(param_1 + 3) = *(uint *)((longlong)param_1 + 0x14);
    return (ulonglong)*(uint *)((longlong)param_1 + 0x14);
  }
  if (bVar7 == 0x42) {
    *(ushort *)((longlong)param_1 + 0x2e) = *(ushort *)((longlong)param_1 + 0x14);
    return (ulonglong)*(ushort *)((longlong)param_1 + 0x14);
  }
  if (bVar7 == 0x43) {
    *(undefined1 *)((longlong)param_1 + 0x4e) = *(undefined1 *)((longlong)param_1 + 0x14);
    return CONCAT71((int7)(uVar6 >> 8),*(undefined1 *)((longlong)param_1 + 0x14));
  }
  if (bVar7 == 0x46) {
    *(uint *)((longlong)param_1 + 0x24) = *(uint *)((longlong)param_1 + 0x14);
    return (ulonglong)*(uint *)((longlong)param_1 + 0x14);
  }
  if (bVar7 == 0x47) {
    *(ushort *)(param_1 + 6) = *(ushort *)((longlong)param_1 + 0x14);
    return (ulonglong)*(ushort *)((longlong)param_1 + 0x14);
  }
  if (bVar7 == 0x48) {
    uVar6 = (ulonglong)*(ushort *)((longlong)param_1 + 0x14);
    *(ushort *)((longlong)param_1 + 0x2c) = *(ushort *)((longlong)param_1 + 0x14);
  }
  return uVar6;
}

