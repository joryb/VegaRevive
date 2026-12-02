/* Ghidra real-mode pseudocode. ROM offset 0x101a */

void __cdecl16near FUN_c000_101a(void)

{
  int unaff_SI;
  undefined1 uVar1;
  
  uVar1 = 1;
  while( true ) {
    FUN_c000_0fe2();
    if ((bool)uVar1) break;
    FUN_c000_0fc4();
    FUN_c000_294e();
    unaff_SI = unaff_SI + 8;
    uVar1 = unaff_SI == 0;
    FUN_c000_27da();
  }
  FUN_c000_2c5d();
  return;
}

