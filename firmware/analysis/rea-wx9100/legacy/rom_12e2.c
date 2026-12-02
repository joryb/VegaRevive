/* Ghidra real-mode pseudocode. ROM offset 0x12e2 */

undefined2 __cdecl16near FUN_c000_12e2(void)

{
  undefined2 uVar1;
  undefined1 uVar2;
  
  FUN_c000_101a();
  FUN_c000_1984();
  FUN_c000_148c();
  FUN_c000_115f();
  FUN_c000_134b();
  FUN_c000_1382();
  uVar2 = 1;
  while( true ) {
    FUN_c000_0fe2();
    if ((bool)uVar2) break;
    uVar1 = FUN_c000_0fc4();
    FUN_c000_1add(uVar1);
  }
  FUN_c000_14d8();
  uVar1 = FUN_c000_282a();
  return uVar1;
}

