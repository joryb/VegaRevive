/* Ghidra real-mode pseudocode. ROM offset 0x2e93 */

void __cdecl16near FUN_c000_2e93(void)

{
  uint uVar1;
  int in_AX;
  uint uVar2;
  int iVar3;
  uint uVar4;
  undefined2 unaff_ES;
  undefined2 unaff_DS;
  bool bVar5;
  uint local_c;
  
  uVar2 = 0xffff;
  uVar4 = 0xffff;
  for (iVar3 = 0x20 - (uint)*(byte *)(*(int *)(in_AX + 0x26) + 1); iVar3 != 0; iVar3 = iVar3 + -1) {
    uVar1 = uVar4 & 1;
    uVar4 = uVar4 >> 1;
    uVar2 = (uint)(CONCAT12(uVar1 != 0,uVar2) >> 1);
  }
  for (local_c = (uint)*(byte *)(*(int *)(in_AX + 0x26) + 2); local_c != 0; local_c = local_c - 1) {
    bVar5 = (int)uVar2 < 0;
    uVar2 = uVar2 << 1;
    uVar4 = uVar4 << 1 | (uint)bVar5;
  }
  *(uint *)(in_AX + 0x1c) = *(uint *)(in_AX + 0x1c) | uVar2;
  *(uint *)(in_AX + 0x1e) = *(uint *)(in_AX + 0x1e) | uVar4;
  return;
}

