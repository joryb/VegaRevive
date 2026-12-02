/* Ghidra real-mode pseudocode. ROM offset 0x282a */

undefined2 __cdecl16near FUN_c000_282a(void)

{
  int unaff_SI;
  undefined2 unaff_DS;
  
  FUN_c000_2846();
  return *(undefined2 *)(unaff_SI + 4);
}

