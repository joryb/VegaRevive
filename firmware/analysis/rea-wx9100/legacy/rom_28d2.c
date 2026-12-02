/* Ghidra real-mode pseudocode. ROM offset 0x28d2 */

void __cdecl16near FUN_c000_28d2(void)

{
  undefined1 uVar1;
  int unaff_DI;
  undefined2 unaff_DS;
  
  uVar1 = FUN_c000_283d();
  *(undefined1 *)(unaff_DI + 0x10) = uVar1;
  return;
}

