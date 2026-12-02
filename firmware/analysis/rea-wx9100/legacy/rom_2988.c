/* Ghidra real-mode pseudocode. ROM offset 0x2988 */

void __cdecl16near FUN_c000_2988(void)

{
  undefined4 *puVar1;
  undefined2 uVar2;
  undefined2 extraout_var;
  int in_CX;
  undefined4 *unaff_DI;
  undefined2 unaff_ES;
  
  do {
    uVar2 = FUN_c000_2ce5();
    puVar1 = unaff_DI;
    unaff_DI = unaff_DI + 1;
    *puVar1 = CONCAT22(extraout_var,uVar2);
    in_CX = in_CX + -1;
  } while (in_CX != 0);
  return;
}

