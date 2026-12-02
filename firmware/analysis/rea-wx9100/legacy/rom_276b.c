/* Ghidra real-mode pseudocode. ROM offset 0x276b */

void __cdecl16near FUN_c000_276b(void)

{
  int iVar1;
  byte bVar2;
  int unaff_SI;
  int iVar3;
  undefined2 unaff_DS;
  
  iVar1 = FUN_c000_2846();
  bVar2 = 0;
  iVar3 = unaff_SI + 8;
  do {
    if (iVar1 == *(int *)(iVar3 + 0xc)) {
      return;
    }
    iVar3 = iVar3 + 0x10;
    bVar2 = bVar2 + 1;
  } while (bVar2 < *(byte *)(unaff_SI + 6));
  return;
}

