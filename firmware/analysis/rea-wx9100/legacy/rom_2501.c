/* Ghidra real-mode pseudocode. ROM offset 0x2501 */

byte __cdecl16near FUN_c000_2501(void)

{
  byte bVar1;
  
  bVar1 = FUN_c000_2ce5();
  if (bVar1 != 3) {
    if ((bVar1 < 9) || (0xe < bVar1)) {
      return bVar1;
    }
    bVar1 = bVar1 - 8;
  }
  return bVar1;
}

