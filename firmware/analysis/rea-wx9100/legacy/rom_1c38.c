/* Ghidra real-mode pseudocode. ROM offset 0x1c38 */

void __cdecl16near FUN_c000_1c38(void)

{
  undefined1 in_ZF;
  
  FUN_c000_1c66();
  if (!(bool)in_ZF) {
    FUN_c000_1edf();
    if (!(bool)in_ZF) {
      return;
    }
    FUN_c000_1c66();
    if (!(bool)in_ZF) {
      return;
    }
  }
  FUN_c000_2569();
  FUN_c000_2569();
  return;
}

