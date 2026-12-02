/* Ghidra real-mode pseudocode. ROM offset 0x2d4e */

undefined4 __cdecl16near FUN_c000_2d4e(undefined2 param_1,undefined2 param_2)

{
  undefined2 in_AX;
  undefined2 in_DX;
  byte extraout_DH;
  
  FUN_c000_2afe();
  out((uint)extraout_DH << 8,CONCAT22(param_2,param_1));
  return CONCAT22(in_DX,in_AX);
}

