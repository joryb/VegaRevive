/* Ghidra real-mode pseudocode. ROM offset 0x883 */

byte __cdecl16near FUN_c000_0883(void)

{
  byte bVar1;
  
  bVar1 = FUN_c000_2ce5();
  return bVar1 & 6;
}

