/* Ghidra real-mode pseudocode. ROM offset 0x391 */

void __cdecl16near FUN_c000_0391(void)

{
  undefined2 uVar1;
  undefined2 uVar2;
  undefined2 unaff_DS;
  
  uVar1 = DAT_c000_0008;
  if (*(int *)0x409 == 0) {
    *(undefined2 *)0x407 = DAT_c000_0008;
  }
  uVar2 = DAT_c000_03ff;
  *(undefined4 *)0x108 = 0xf000f065;
  *(undefined2 *)0x40 = 0x42a;
  *(undefined2 *)0x42 = uVar1;
  *(undefined2 *)0x1b4 = 0x42a;
  *(undefined2 *)0x1b6 = uVar1;
  *(undefined2 *)0x7c = 0x589e;
  *(undefined2 *)0x7e = uVar1;
  *(undefined2 *)0x10c = 0x5cb1;
  *(undefined2 *)0x10e = uVar1;
  *(undefined2 *)0x4a8 = 0x52d0;
  *(undefined2 *)0x4aa = uVar1;
  uVar2 = DAT_c000_0407;
  *(undefined2 *)0x52d2 = uVar1;
  *(undefined2 *)0x52e2 = uVar1;
  *(undefined2 *)0x52f4 = uVar1;
  return;
}

