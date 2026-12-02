/* Ghidra real-mode pseudocode. ROM offset 0x198e */

void __cdecl16near FUN_c000_198e(void)

{
  int iVar1;
  undefined2 uVar2;
  undefined2 extraout_var;
  long in_EDX;
  
  iVar1 = FUN_c000_1974();
  if (iVar1 != 0) {
    do {
      uVar2 = FUN_c000_2ce5();
      if (CONCAT22(extraout_var,uVar2) == in_EDX) {
        return;
      }
      iVar1 = iVar1 + -1;
    } while (iVar1 != 0);
  }
  return;
}

