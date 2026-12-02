/* Ghidra real-mode pseudocode. ROM offset 0x1178 */

uint __cdecl16near FUN_c000_1178(void)

{
  uint uVar1;
  
  uVar1 = FUN_c000_26b3();
  return uVar1 & 0xeca;
}

