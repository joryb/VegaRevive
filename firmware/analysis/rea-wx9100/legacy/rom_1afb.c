/* Ghidra real-mode pseudocode. ROM offset 0x1afb */

void __cdecl16near FUN_c000_1afb(void)

{
  char cVar1;
  char in_CL;
  int extraout_DX;
  undefined2 unaff_SI;
  undefined1 in_ZF;
  
  FUN_c000_1100();
  FUN_c000_2631();
  if (((bool)in_ZF) && (FUN_c000_248c(), in_CL == '\f')) {
    do {
      cVar1 = FUN_c000_266f(unaff_SI);
      if (cVar1 != '\0') {
        return;
      }
      FUN_c000_299f();
    } while (extraout_DX != 0x1d);
  }
  return;
}

