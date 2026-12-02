/* Ghidra real-mode pseudocode. ROM offset 0xa92 */

void __cdecl16near FUN_c000_0a92(void)

{
  char in_AL;
  
  if (in_AL != '\x01') {
    FUN_c000_2c5d();
    FUN_c000_2c5d();
    FUN_c000_2c5d();
  }
  return;
}

