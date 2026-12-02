/* Ghidra real-mode pseudocode. ROM offset 0x73ac */

undefined1 __cdecl16near FUN_c000_73ac(void)

{
  undefined1 in_AL;
  undefined1 uVar1;
  int in_DX;
  
  out(in_DX,in_AL);
  uVar1 = in(in_DX + 1);
  return uVar1;
}

