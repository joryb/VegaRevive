/* Ghidra real-mode pseudocode. ROM offset 0x2d29 */

undefined4 __cdecl16near FUN_c000_2d29(void)

{
  undefined2 in_AX;
  undefined2 in_DX;
  byte extraout_DH;
  
  FUN_c000_2afe();
  out(CONCAT11(extraout_DH,0x18),DAT_c000_02ed);
  in((uint)extraout_DH << 8);
  return CONCAT22(in_DX,in_AX);
}

