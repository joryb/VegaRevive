/* Ghidra real-mode pseudocode. ROM offset 0x294e */

undefined2 __cdecl16near FUN_c000_294e(void)

{
  undefined2 in_AX;
  int in_CX;
  
  do {
    FUN_c000_2c45();
    in_CX = in_CX + -1;
  } while (in_CX != 0);
  return in_AX;
}

