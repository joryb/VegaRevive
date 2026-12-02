/* Ghidra real-mode pseudocode. ROM offset 0x26c5 */

undefined2 __cdecl16near FUN_c000_26c5(void)

{
  int unaff_SI;
  undefined2 unaff_DS;
  
  FUN_c000_285f();
  return *(undefined2 *)(unaff_SI + 0x38);
}

