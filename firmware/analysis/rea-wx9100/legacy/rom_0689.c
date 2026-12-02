/* Ghidra real-mode pseudocode. ROM offset 0x689 */

undefined2 __cdecl16near FUN_c000_0689(void)

{
  char cVar1;
  undefined2 in_AX;
  undefined2 in_CX;
  uint in_BX;
  int unaff_SI;
  undefined1 uVar2;
  
  FUN_c000_0fc4();
  FUN_c000_279b();
  FUN_c000_27ac();
  if ((char)in_CX != '\0') {
    if ((char)((uint)in_CX >> 8) != '\0') {
      FUN_c000_2922();
      in_BX = unaff_SI + 0x148;
      FUN_c000_2c89();
    }
    FUN_c000_08d3();
    uVar2 = (in_BX & 4) == 0;
    if (!(bool)uVar2) {
      FUN_c000_1100();
      FUN_c000_2635();
      if ((bool)uVar2) goto LAB_c000_06f0;
    }
    FUN_c000_06f5();
    cVar1 = FUN_c000_1b28();
    FUN_c000_2ce5();
    if (cVar1 == '\0') {
      FUN_c000_06fe();
    }
    FUN_c000_2c89();
  }
LAB_c000_06f0:
  FUN_c000_08d3();
  return in_AX;
}

