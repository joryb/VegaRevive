/* Ghidra real-mode pseudocode. ROM offset 0x28c6 */

undefined2 __cdecl16near FUN_c000_28c6(void)

{
  undefined2 in_AX;
  int unaff_DI;
  undefined2 unaff_DS;
  
  FUN_c000_283d();
  *(uint *)(unaff_DI + 0x10) = *(uint *)(unaff_DI + 0x10) | 1;
  return in_AX;
}

