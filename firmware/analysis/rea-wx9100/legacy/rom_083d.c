/* Ghidra real-mode pseudocode. ROM offset 0x83d */

void __cdecl16near FUN_c000_083d(void)

{
  uint uVar1;
  int unaff_SI;
  
  uVar1 = unaff_SI + 0x14c;
  FUN_c000_087c();
  FUN_c000_08d3();
  if ((uVar1 & 4) != 0) {
    FUN_c000_08e1();
    FUN_c000_2ab5();
    FUN_c000_2988();
    FUN_c000_08c9();
    FUN_c000_1100();
    FUN_c000_2ac0();
  }
  FUN_c000_2a75();
  FUN_c000_0755();
  return;
}

