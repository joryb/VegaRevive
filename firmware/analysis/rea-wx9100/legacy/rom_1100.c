/* Ghidra real-mode pseudocode. ROM offset 0x1100 */

undefined4 __cdecl16near FUN_c000_1100(void)

{
  undefined2 in_AX;
  undefined2 uVar1;
  
  uVar1 = FUN_c000_2ce5();
  return CONCAT22(uVar1,in_AX);
}

