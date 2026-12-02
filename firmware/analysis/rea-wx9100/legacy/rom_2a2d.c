/* Ghidra real-mode pseudocode. ROM offset 0x2a2d */

void __cdecl16near FUN_c000_2a2d(void)

{
  undefined2 uVar1;
  undefined2 extraout_var;
  int unaff_SI;
  undefined2 unaff_DS;
  
  FUN_c000_2ad9();
  uVar1 = FUN_c000_2874();
  *(undefined4 *)(unaff_SI + 4) = CONCAT22(extraout_var,uVar1);
  *(undefined2 *)(unaff_SI + 8) = 0x20;
  return;
}

