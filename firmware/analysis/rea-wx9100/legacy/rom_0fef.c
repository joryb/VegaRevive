/* Ghidra real-mode pseudocode. ROM offset 0xfef */

uint __cdecl16near FUN_c000_0fef(void)

{
  uint *puVar1;
  uint uVar2;
  uint in_CX;
  uint *unaff_DI;
  undefined2 unaff_DS;
  
  uVar2 = FUN_c000_2868();
  if (uVar2 != 0) {
    do {
      puVar1 = unaff_DI;
      unaff_DI = unaff_DI + 1;
    } while (uVar2 != *puVar1);
  }
  do {
    uVar2 = *unaff_DI;
    if (uVar2 == 0xffff) {
      return 0;
    }
    unaff_DI = unaff_DI + 1;
  } while ((in_CX & uVar2) == 0);
  return uVar2;
}

