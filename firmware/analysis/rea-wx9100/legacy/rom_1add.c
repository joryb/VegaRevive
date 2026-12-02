/* Ghidra real-mode pseudocode. ROM offset 0x1add */

void __cdecl16near FUN_c000_1add(void)

{
  int extraout_DX;
  undefined1 uVar1;
  
  FUN_c000_248c();
  FUN_c000_108b();
  uVar1 = extraout_DX == 0;
  if ((bool)uVar1) {
    FUN_c000_1100();
    FUN_c000_2631();
    if ((bool)uVar1) {
      FUN_c000_253d();
      return;
    }
  }
  else {
    FUN_c000_2454();
  }
  return;
}

