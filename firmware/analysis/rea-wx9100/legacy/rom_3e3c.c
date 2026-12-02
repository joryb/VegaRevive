/* Ghidra real-mode pseudocode. ROM offset 0x3e3c */

void __cdecl16near FUN_c000_3e3c(void)

{
  int *piVar1;
  byte bVar2;
  int in_AX;
  int iVar3;
  undefined2 unaff_ES;
  undefined2 unaff_SS;
  undefined2 unaff_DS;
  
  bVar2 = *(byte *)*(undefined2 *)(*(int *)(in_AX + 2) + 2);
  *(undefined1 *)(in_AX + 0x3d) = 0;
  while (*(byte *)(in_AX + 0x3d) < 8) {
    *(undefined1 *)(in_AX + (uint)*(byte *)(in_AX + 0x3d) + 0x35) =
         *(undefined1 *)(*(int *)(*(int *)(in_AX + 2) + 2) + (uint)*(byte *)(in_AX + 0x3d));
    *(char *)(in_AX + 0x3d) = *(char *)(in_AX + 0x3d) + '\x01';
  }
  iVar3 = (uint)bVar2 * 4;
  piVar1 = (int *)(*(int *)(in_AX + 2) + 2);
  *piVar1 = *piVar1 + (uint)*(byte *)(iVar3 + -0x73f1);
  *(byte *)(in_AX + 0x2d) = *(byte *)(*(int *)(in_AX + 0x28) + 1) & 7;
  *(byte *)(in_AX + 0x2b) = *(byte *)(*(int *)(in_AX + 0x28) + 1) >> 3 & 7;
  *(byte *)(in_AX + 0x2a) = *(byte *)(*(int *)(in_AX + 0x28) + 1) >> 6;
  *(undefined1 *)(in_AX + 0x2c) = *(undefined1 *)(iVar3 + -0x73f2);
  return;
}

