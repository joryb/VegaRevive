/* Ghidra real-mode pseudocode. ROM offset 0x2bca */

undefined4 __cdecl16near FUN_c000_2bca(void)

{
  undefined2 in_AX;
  undefined2 in_DX;
  undefined1 in_BL;
  undefined1 in_BH;
  
  out(0xcf8,CONCAT31(CONCAT21((int)CONCAT31(0x80,in_BH),in_BL),(char)in_DX) & 0xfffffffc);
  return CONCAT22(in_DX,in_AX);
}

