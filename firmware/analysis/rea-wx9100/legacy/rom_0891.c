/* Ghidra real-mode pseudocode. ROM offset 0x891 */

void __cdecl16near FUN_c000_0891(void)

{
  int iVar1;
  undefined2 in_BX;
  
  iVar1 = FUN_c000_08a4();
  if (iVar1 == 0x401) {
    FUN_c000_2ce5(in_BX);
  }
  return;
}

