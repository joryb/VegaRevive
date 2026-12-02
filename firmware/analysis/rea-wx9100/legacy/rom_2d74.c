/* Ghidra real-mode pseudocode. ROM offset 0x2d74 */

undefined4 __cdecl16near FUN_c000_2d74(void)

{
  undefined2 in_AX;
  undefined4 uVar1;
  undefined2 in_DX;
  undefined1 extraout_DH;
  
  FUN_c000_2afe();
  uVar1 = in(CONCAT11(extraout_DH,0x18));
  DAT_c000_02ed = (int)uVar1;
  return CONCAT22(in_DX,in_AX);
}

