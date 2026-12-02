/* Ghidra real-mode pseudocode. ROM offset 0x2a75 */

void __cdecl16near FUN_c000_2a75(void)

{
  undefined1 uVar1;
  undefined2 uVar2;
  undefined2 extraout_var;
  undefined2 in_BX;
  int unaff_SI;
  undefined2 unaff_DS;
  
  FUN_c000_285f();
  uVar1 = FUN_c000_2ce5(in_BX);
  uVar2 = FUN_c000_2ce5(in_BX);
  *(undefined4 *)(unaff_SI + 0x34) = CONCAT31((int3)(CONCAT22(extraout_var,uVar2) >> 8),uVar1);
  return;
}

