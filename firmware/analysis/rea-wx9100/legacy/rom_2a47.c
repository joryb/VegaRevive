/* Ghidra real-mode pseudocode. ROM offset 0x2a47 */

undefined2 __cdecl16near FUN_c000_2a47(void)

{
  int unaff_SI;
  
  FUN_c000_2874();
  return (int)(*(long *)(unaff_SI + 4) << 10);
}

