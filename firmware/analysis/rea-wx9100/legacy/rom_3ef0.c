/* Ghidra real-mode pseudocode. ROM offset 0x3ef0 */

int __cdecl16near FUN_c000_3ef0(void)

{
  int iVar1;
  int in_AX;
  undefined2 unaff_ES;
  undefined2 unaff_DS;
  
  iVar1 = *(int *)(in_AX + 2);
  return *(int *)(*(int *)(iVar1 + 0x48) + iVar1 + 0x20) + iVar1 + 4;
}

