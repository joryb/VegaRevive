/* Ghidra real-mode pseudocode. ROM offset 0x71c */

void __cdecl16near FUN_c000_071c(void)

{
  undefined2 uVar1;
  undefined2 extraout_var;
  
  uVar1 = FUN_c000_2ce5();
  if (CONCAT22(extraout_var,uVar1) == -0x100) {
    FUN_c000_2ce5();
  }
  return;
}

