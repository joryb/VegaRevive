/* Ghidra real-mode pseudocode. ROM offset 0x266f */

byte __cdecl16near FUN_c000_266f(void)

{
  char cVar1;
  byte bVar2;
  
  cVar1 = FUN_c000_2ce5();
  if (cVar1 == '\0') {
    return 0;
  }
  bVar2 = 2;
  FUN_c000_2922();
  return (bVar2 & 2) >> 1;
}

