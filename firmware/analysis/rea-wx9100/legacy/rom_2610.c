/* Ghidra real-mode pseudocode. ROM offset 0x2610 */

void __cdecl16near FUN_c000_2610(void)

{
  char extraout_DL;
  undefined1 in_ZF;
  
  FUN_c000_2ce5();
  FUN_c000_2631();
  if ((!(bool)in_ZF) && (extraout_DL == '\x13')) {
    FUN_c000_268a();
  }
  return;
}

