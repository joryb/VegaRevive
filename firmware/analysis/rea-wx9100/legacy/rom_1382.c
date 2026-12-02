/* Ghidra real-mode pseudocode. ROM offset 0x1382 */

byte __cdecl16near FUN_c000_1382(void)

{
  byte bVar1;
  undefined1 in_ZF;
  
  bVar1 = FUN_c000_26c5();
  if ((bool)in_ZF) {
    return bVar1;
  }
  FUN_c000_26b3();
  FUN_c000_26bc();
  bVar1 = FUN_c000_248c();
  return bVar1 | 1;
}

