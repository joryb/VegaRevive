/* Ghidra real-mode pseudocode. ROM offset 0x6fe */

void __cdecl16near FUN_c000_06fe(void)

{
  char cVar1;
  undefined1 in_ZF;
  
  FUN_c000_071c();
  if ((bool)in_ZF) {
    cVar1 = FUN_c000_08a4();
    if (cVar1 == '\x01') {
      FUN_c000_0738();
    }
  }
  return;
}

