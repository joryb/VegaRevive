/* Ghidra real-mode pseudocode. ROM offset 0x1185 */

void __cdecl16near FUN_c000_1185(void)

{
  undefined1 in_ZF;
  
  FUN_c000_290c();
  FUN_c000_28d9();
  FUN_c000_28ba();
  if ((bool)in_ZF) {
    FUN_c000_2a59();
    FUN_c000_283c();
    FUN_c000_28c6();
  }
  return;
}

