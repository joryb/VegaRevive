/* Ghidra real-mode pseudocode. ROM offset 0x755 */

void __cdecl16near FUN_c000_0755(void)

{
  uint uVar1;
  char cVar2;
  uint uVar3;
  int unaff_SI;
  bool bVar4;
  
  FUN_c000_0fc4();
  uVar3 = unaff_SI + 0x14c;
  FUN_c000_087c();
  uVar1 = FUN_c000_08d3();
  if ((uVar3 & 8) == 0) {
    uVar1 = FUN_c000_1100();
  }
  uVar3 = unaff_SI + 0x2b8;
  FUN_c000_2c45();
  if ((uVar1 & 0xec8) == 0) {
    if ((uVar1 & 2) != 0) {
      FUN_c000_08ad();
      FUN_c000_2ab5();
      FUN_c000_0b24();
      FUN_c000_2a6c();
      FUN_c000_08bf();
      FUN_c000_2a95();
      FUN_c000_0ae4();
    }
  }
  else {
    FUN_c000_08d3();
    bVar4 = (uVar3 & 8) == 0;
    if (!bVar4) {
      uVar3 = unaff_SI + 0x28;
      FUN_c000_0883();
      if (bVar4) {
        FUN_c000_07fa();
        return;
      }
    }
    cVar2 = '\x02';
    FUN_c000_08ad();
    FUN_c000_08d3();
    if ((uVar3 & 4) == 0) {
      FUN_c000_169d();
      FUN_c000_08bf();
      return;
    }
    FUN_c000_08e1();
    FUN_c000_0ae4();
    FUN_c000_08c9();
    if (cVar2 == '\0') {
      FUN_c000_08bf();
      return;
    }
  }
  return;
}

