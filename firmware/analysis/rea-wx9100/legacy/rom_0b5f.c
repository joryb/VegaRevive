/* Ghidra real-mode pseudocode. ROM offset 0xb5f */

void __cdecl16near FUN_c000_0b5f(void)

{
  uint uVar1;
  undefined2 uVar2;
  byte in_BL;
  bool bVar3;
  undefined1 uVar4;
  
  bVar3 = true;
  FUN_c000_2a18();
  if (bVar3) {
    FUN_c000_115f();
    uVar4 = 1;
    while( true ) {
      uVar1 = FUN_c000_0fe2();
      if ((bool)uVar4) break;
      uVar4 = (uVar1 & 0xec8) == 0;
      if (!(bool)uVar4) {
        FUN_c000_0689();
        uVar4 = (in_BL & 4) == 0;
        if ((!(bool)uVar4) || (uVar4 = (in_BL & 0x18) == 0, !(bool)uVar4)) {
          uVar2 = FUN_c000_0bbe();
          FUN_c000_0755(uVar2);
        }
      }
    }
    FUN_c000_0bb4();
    if ((bool)uVar4) {
      FUN_c000_0bce();
      FUN_c000_0755();
    }
  }
  return;
}

