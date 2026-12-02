/* Ghidra real-mode pseudocode. ROM offset 0x8e1 */

void __cdecl16near FUN_c000_08e1(void)

{
  uint uVar1;
  int iVar2;
  uint extraout_DX;
  int iVar3;
  undefined2 unaff_DS;
  
  iVar2 = 8;
  do {
    FUN_c000_2ce5();
    FUN_c000_0a92();
    iVar2 = iVar2 + -1;
  } while (iVar2 != 0);
  uVar1 = FUN_c000_2ce5();
  iVar2 = 4;
  iVar3 = 0x96e;
  do {
    if ((*(uint *)(iVar3 + 6) & uVar1) != 0) {
      FUN_c000_2c45();
      FUN_c000_2c5d();
      uVar1 = extraout_DX;
    }
    iVar3 = iVar3 + 8;
    iVar2 = iVar2 + -1;
  } while (iVar2 != 0);
  iVar2 = 4;
  do {
    iVar3 = FUN_c000_2ce5();
    if (iVar3 != 0) {
      FUN_c000_0a51();
      FUN_c000_098e();
    }
    iVar2 = iVar2 + -1;
  } while (iVar2 != 0);
  FUN_c000_08bf();
  iVar2 = FUN_c000_08a4();
  if (iVar2 == 0x401) {
    FUN_c000_2ce5();
    FUN_c000_08bf();
  }
  return;
}

