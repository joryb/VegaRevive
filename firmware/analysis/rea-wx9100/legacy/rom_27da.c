/* Ghidra real-mode pseudocode. ROM offset 0x27da */

undefined2 __cdecl16near FUN_c000_27da(void)

{
  undefined2 in_AX;
  uint uVar1;
  uint uVar2;
  undefined2 uVar3;
  undefined2 extraout_var;
  int unaff_DI;
  
  uVar1 = FUN_c000_2c45();
  uVar2 = FUN_c000_282a();
  if ((uVar2 & uVar1) != 0) {
    uVar3 = FUN_c000_276b();
    if (unaff_DI != 0) {
      FUN_c000_2c45(CONCAT22(extraout_var,uVar3));
      FUN_c000_2c45();
      FUN_c000_279b();
      FUN_c000_27ac();
      FUN_c000_2c45();
    }
  }
  return in_AX;
}

