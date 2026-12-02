/* Ghidra real-mode pseudocode. ROM offset 0x1649 */

void __cdecl16near FUN_c000_1649(void)

{
  char cVar1;
  char extraout_AH;
  int in_CX;
  int unaff_DI;
  undefined2 unaff_DS;
  
  cVar1 = FUN_c000_2886();
  do {
    if (extraout_AH == *(char *)(unaff_DI + 0x1a)) {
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

