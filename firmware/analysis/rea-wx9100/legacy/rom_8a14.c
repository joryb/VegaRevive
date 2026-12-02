/* Ghidra real-mode pseudocode. ROM offset 0x8a14 */

void __cdecl16near FUN_c000_8a14(void)

{
  byte bVar1;
  char extraout_DL;
  undefined2 unaff_DS;
  bool bVar2;
  
  bVar2 = (*(byte *)0x489 & 2) == 0;
  if (!bVar2) {
    bVar1 = in(0x3cc);
    bVar2 = (bVar1 & 1) == 0;
    if (bVar2) {
      FUN_c000_7711();
      if (bVar2) {
        return;
      }
      FUN_c000_73c5();
      return;
    }
    bVar2 = false;
  }
  FUN_c000_7711();
  if ((bVar2) || (FUN_c000_73c5(), extraout_DL == -0x2c)) {
    return;
  }
  return;
}

