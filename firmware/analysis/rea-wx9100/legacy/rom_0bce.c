/* Ghidra real-mode pseudocode. ROM offset 0xbce */

undefined4 __cdecl16near FUN_c000_0bce(void)

{
  undefined2 in_AX;
  int in_CX;
  undefined2 in_DX;
  undefined1 in_ZF;
  
  FUN_c000_0bb4();
  if ((bool)in_ZF) {
    FUN_c000_0fe2();
  }
  else if (in_CX != 2) {
    FUN_c000_1523();
  }
  return CONCAT22(in_DX,in_AX);
}

