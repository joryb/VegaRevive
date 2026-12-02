/* Ghidra real-mode pseudocode. ROM offset 0x134b */

void __cdecl16near FUN_c000_134b(void)

{
  byte in_BL;
  int *unaff_DI;
  undefined2 unaff_DS;
  undefined1 in_ZF;
  
  FUN_c000_0fc4();
  if (!(bool)in_ZF) {
    FUN_c000_248c();
    FUN_c000_0689();
    if ((in_BL & 4) == 0) {
      FUN_c000_2ab5();
      if (*unaff_DI == 0) {
        FUN_c000_282a();
        FUN_c000_2833();
        return;
      }
    }
    FUN_c000_115f();
    FUN_c000_083d();
  }
  return;
}

