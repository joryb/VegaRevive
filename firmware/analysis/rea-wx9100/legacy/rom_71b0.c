/* Ghidra real-mode pseudocode. ROM offset 0x71b0 */

byte __cdecl16near FUN_c000_71b0(void)

{
  byte bVar1;
  byte in_AH;
  
  bVar1 = in(0x3cc);
  bVar1 = bVar1 & 0xfe | in_AH;
  out(0x3c2,bVar1);
  return bVar1;
}

