/* Ghidra real-mode pseudocode. ROM offset 0x40d */

void __cdecl16near FUN_c000_040d(void)

{
  undefined2 uVar1;
  undefined2 extraout_var;
  undefined2 extraout_var_00;
  undefined2 unaff_DS;
  
  FUN_c000_11b5();
  *(undefined2 *)0x2ae = extraout_var;
  uVar1 = FUN_c000_11b5();
  *(undefined4 *)0x298 = CONCAT22(extraout_var_00,uVar1);
  return;
}

