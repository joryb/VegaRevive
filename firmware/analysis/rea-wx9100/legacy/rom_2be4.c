/* Ghidra real-mode pseudocode. ROM offset 0x2be4 */

undefined4 __cdecl16near FUN_c000_2be4(void)

{
  undefined4 uVar1;
  undefined2 in_DX;
  
  uVar1 = in(0xcfc);
  return CONCAT22(in_DX,(int)uVar1);
}

