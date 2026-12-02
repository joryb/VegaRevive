/* Ghidra real-mode pseudocode. ROM offset 0x626 */

void __cdecl16near FUN_c000_0626(void)

{
  char *pcVar1;
  byte bVar2;
  int iVar3;
  char *pcVar4;
  
  if (0x80 < DAT_c000_0002) {
    DAT_c000_0002 = 0x80;
  }
  iVar3 = (uint)DAT_c000_0002 << 9;
  pcVar4 = (char *)0x0;
  bVar2 = 0;
  do {
    pcVar1 = pcVar4;
    pcVar4 = pcVar4 + 1;
    bVar2 = bVar2 + *pcVar1;
    iVar3 = iVar3 + -1;
  } while (iVar3 != 0);
  DAT_c000_0021 = ~bVar2 + 1;
  return;
}

