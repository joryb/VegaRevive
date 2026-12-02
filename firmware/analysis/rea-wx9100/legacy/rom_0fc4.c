/* Ghidra real-mode pseudocode. ROM offset 0xfc4 */

void __cdecl16near FUN_c000_0fc4(void)

{
  uint in_AX;
  uint uVar1;
  
  uVar1 = FUN_c000_282a();
  if ((in_AX & uVar1) != 0) {
    FUN_c000_26d2();
  }
  return;
}

