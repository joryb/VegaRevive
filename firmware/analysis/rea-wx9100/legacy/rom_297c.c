/* Ghidra real-mode pseudocode. ROM offset 0x297c */

void __cdecl16near FUN_c000_297c(void)

{
  int in_CX;
  
  do {
    FUN_c000_2c45();
    in_CX = in_CX + -1;
  } while (in_CX != 0);
  return;
}

