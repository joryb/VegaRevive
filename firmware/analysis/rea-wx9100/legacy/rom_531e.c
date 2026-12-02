/* Ghidra real-mode pseudocode. ROM offset 0x531e */

void __cdecl16near FUN_c000_531e(void)

{
  undefined2 uVar1;
  uint in_CX;
  
  uVar1 = DAT_c000_03ff;
  *(undefined2 *)0x487 = 0xf960;
  *(undefined1 *)0x48a = 0xb;
  *(byte *)0x489 = *(byte *)0x489 & 0x17 | 0x11;
  FUN_c000_71b0();
  *(byte *)0x410 = *(byte *)0x410 & 0xcf;
  *(byte *)0x410 = *(byte *)0x410 | 0x20;
  *(undefined2 *)0x463 = 0x3d4;
  FUN_c000_0bce();
  if ((in_CX & 2) == 0) {
    FUN_c000_0b5f();
  }
  FUN_c000_47bb();
  return;
}

