/* Ghidra real-mode pseudocode. ROM offset 0x1615 */

void __cdecl16near FUN_c000_1615(void)

{
  char cVar1;
  int in_CX;
  undefined4 in_EDX;
  int unaff_DI;
  undefined2 unaff_DS;
  
  cVar1 = FUN_c000_2886();
  do {
    if (((int)in_EDX == *(int *)(unaff_DI + 2)) &&
       ((int)((ulong)in_EDX >> 0x10) == *(int *)(unaff_DI + 6))) {
      if (cVar1 == '\0') {
        return;
      }
      if (cVar1 == *(char *)(unaff_DI + 0x1b)) {
        return;
      }
    }
    unaff_DI = unaff_DI + 0x1c;
    in_CX = in_CX + -1;
    if (in_CX == 0) {
      return;
    }
  } while( true );
}

