/* Ghidra real-mode pseudocode. ROM offset 0x7fa */

void __cdecl16near FUN_c000_07fa(void)

{
  uint in_BX;
  
  FUN_c000_08ad();
  FUN_c000_08bf();
  FUN_c000_08d3();
  if ((in_BX & 4) == 0) {
    FUN_c000_169d();
    FUN_c000_082e();
    return;
  }
  FUN_c000_08e1();
  FUN_c000_0891();
  FUN_c000_082e();
  FUN_c000_0ae4();
  return;
}

