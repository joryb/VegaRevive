/* Ghidra real-mode pseudocode. ROM offset 0x26d2 */

undefined4 __cdecl16near FUN_c000_26d2(void)

{
  int iVar1;
  uint in_AX;
  undefined2 in_DX;
  
  iVar1 = 0;
  if (in_AX != 0) {
    for (; (in_AX >> iVar1 & 1) == 0; iVar1 = iVar1 + 1) {
    }
  }
  return CONCAT22(in_DX,in_AX);
}

