/* Ghidra real-mode pseudocode. ROM offset 0x2ac0 */

void __cdecl16near FUN_c000_2ac0(void)

{
  byte bVar1;
  char in_CH;
  int unaff_SI;
  undefined2 unaff_DS;
  
  FUN_c000_285f();
  bVar1 = *(byte *)(unaff_SI + 0x24);
  if (in_CH != '\0') {
    *(char *)(unaff_SI + 0x33) = in_CH;
    bVar1 = bVar1 | 2;
  }
  *(byte *)(unaff_SI + 0x24) = bVar1;
  return;
}

