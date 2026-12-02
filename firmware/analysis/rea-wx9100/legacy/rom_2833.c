/* Ghidra real-mode pseudocode. ROM offset 0x2833 */

void __cdecl16near FUN_c000_2833(void)

{
  undefined2 uVar1;
  int unaff_SI;
  undefined2 unaff_DS;
  
  uVar1 = FUN_c000_2846();
  *(undefined2 *)(unaff_SI + 4) = uVar1;
  return;
}

