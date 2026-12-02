/* Ghidra real-mode pseudocode. ROM offset 0x738 */

undefined4 __cdecl16near FUN_c000_0738(void)

{
  undefined2 in_AX;
  int in_CX;
  undefined2 in_DX;
  
  do {
    FUN_c000_2ce5();
    in_CX = in_CX + -1;
  } while (in_CX != 0);
  return CONCAT22(in_DX,in_AX);
}

