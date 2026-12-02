/* Ghidra real-mode pseudocode. ROM offset 0x194b */

void __cdecl16near FUN_c000_194b(void)

{
  int iVar1;
  bool bVar2;
  
  bVar2 = true;
  FUN_c000_1615();
  if (bVar2) {
    FUN_c000_198e();
    if (!bVar2) {
      iVar1 = FUN_c000_1974();
      if (iVar1 + 1U < 5) {
        FUN_c000_2c45();
        FUN_c000_197b();
        FUN_c000_2c45();
      }
    }
  }
  return;
}

