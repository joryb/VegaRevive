/* Ghidra real-mode pseudocode. ROM offset 0x2afe */

undefined4 __cdecl16near FUN_c000_2afe(void)

{
  byte bVar1;
  undefined2 in_AX;
  byte extraout_AH;
  
  bVar1 = in(0x3c3);
  if (bVar1 == 0) {
    FUN_c000_2bf4();
    bVar1 = extraout_AH;
  }
  in((uint)bVar1 << 8);
  return CONCAT22((uint)bVar1 << 8,in_AX);
}

