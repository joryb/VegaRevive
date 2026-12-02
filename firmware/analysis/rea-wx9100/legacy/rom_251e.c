/* Ghidra real-mode pseudocode. ROM offset 0x251e */

char __cdecl16near FUN_c000_251e(void)

{
  char cVar1;
  char cVar2;
  undefined2 in_DX;
  
  cVar1 = '\0';
  cVar2 = (char)in_DX;
  if (((cVar2 != '\x1e') && (cVar1 = '\x02', cVar2 != ' ')) && (cVar1 = '\x04', cVar2 != '!')) {
    cVar1 = '\x06';
  }
  return cVar1 + (char)((uint)in_DX >> 8) + -0x21;
}

