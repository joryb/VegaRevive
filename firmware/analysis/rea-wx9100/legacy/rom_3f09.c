/* Ghidra real-mode pseudocode. ROM offset 0x3f09 */

/* WARNING: Restarted to delay deadcode elimination for space: stack */

uint __cdecl16near FUN_c000_3f09(void)

{
  int *in_AX;
  uint uVar1;
  byte bVar2;
  byte extraout_DL;
  int *piVar3;
  undefined2 unaff_SS;
  undefined2 unaff_DS;
  undefined1 uStack0000;
  int *local_4a;
  int *local_48;
  undefined1 *puStack_46;
  int *local_44;
  undefined1 local_42 [16];
  undefined4 local_32;
  undefined2 local_2a;
  int local_24;
  int local_22;
  byte local_1b;
  byte local_19;
  byte local_18;
  undefined1 local_16;
  int *local_c;
  
  local_4a = in_AX;
  local_22 = FUN_c000_3ef0();
  local_24 = *(int *)(local_22 + 0x2e) + in_AX[1] + 4;
  local_22 = FUN_c000_3ed2();
  uVar1 = FUN_c000_3f06();
  local_19 = (byte)uVar1;
  if (*(int *)(local_22 + (uVar1 & 0xff) * 2) == 0) {
LAB_c000_40b9:
    return uVar1 & 0xff00;
  }
  local_1b = local_1b & 0xf9;
  local_16 = 0;
  local_2a = 0;
  local_32 = 0;
  local_c = (int *)0x0;
  do {
    piVar3 = (int *)(local_22 + (uint)local_19 * 2);
    if (*piVar3 == 0) {
      local_18 = 0x83;
    }
    else {
      bVar2 = (char)*(undefined2 *)(*piVar3 + in_AX[1] + 4) + 9;
      if ((bVar2 & 0xfe) != 0) {
        uVar1 = (uint)(bVar2 >> 1);
        do {
          local_4a = (int *)0x0;
          uVar1 = uVar1 - 1;
        } while (uVar1 != 0);
      }
      local_48 = (int *)&local_4a;
      if (&uStack0000 == (undefined1 *)0x4a) {
        local_18 = 0x87;
        local_48 = (int *)0x0;
      }
      else {
        puStack_46 = local_42;
        local_44 = local_c;
        local_18 = 0;
        local_c = (int *)&local_4a;
      }
    }
    do {
      if (0x10 < local_18) {
LAB_c000_40ae:
        uVar1 = 0;
        if (local_18 != 0x10) {
          return (uint)local_18;
        }
        goto LAB_c000_40b9;
      }
      local_18 = 0;
      while (local_18 == 0) {
        local_22 = local_48[1];
        if (*(char *)local_48[1] == '[') {
          local_18 = 0x10;
          local_48 = (int *)local_48[3];
          local_c = local_48;
          if (local_48 != (int *)0x0) {
            *local_4a = *local_4a +
                        (uint)(((byte)((uint)*(undefined2 *)(*local_48 + 4) >> 8) & 0x7f) >> 2) * -4
            ;
          }
        }
        else {
          FUN_c000_3e3c();
          FUN_c000_40c3();
          (*(code *)*(undefined2 *)((uint)extraout_DL * 4 + -0x73f4))();
        }
      }
      if (local_c == (int *)0x0) goto LAB_c000_40ae;
    } while (local_18 != 1);
  } while( true );
}

