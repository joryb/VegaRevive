/* Ghidra real-mode pseudocode. ROM offset 0x89ee */

void __cdecl16near FUN_c000_89ee(void)

{
  char cVar1;
  int in_BX;
  int *piVar2;
  undefined2 unaff_DS;
  
  cVar1 = '\0';
  piVar2 = (int *)0x8a92;
  do {
    if ((in_BX == *piVar2) ||
       (in_BX = CONCAT11((char)in_BX,(char)((uint)in_BX >> 8)), in_BX == *piVar2))
    goto LAB_c000_8a10;
    piVar2 = piVar2 + 1;
    cVar1 = cVar1 + '\x01';
  } while (cVar1 <= DAT_c000_8a8e);
  cVar1 = -1;
LAB_c000_8a10:
  *(char *)0x48a = cVar1;
  return;
}

