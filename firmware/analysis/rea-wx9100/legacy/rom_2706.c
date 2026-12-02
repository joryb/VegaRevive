/* Ghidra real-mode pseudocode. ROM offset 0x2706 */

void __cdecl16near FUN_c000_2706(void)

{
  char cVar1;
  int in_BX;
  char *pcVar2;
  int unaff_SI;
  undefined2 unaff_DS;
  
  if (in_BX != 0) {
    cVar1 = FUN_c000_2846();
    for (pcVar2 = (char *)(in_BX + unaff_SI); (*pcVar2 != -1 && (cVar1 != *pcVar2));
        pcVar2 = pcVar2 + (byte)pcVar2[1]) {
    }
  }
  return;
}

