/* Ghidra real-mode pseudocode. ROM offset 0x2df5 */

void __cdecl16near FUN_c000_2df5(void)

{
  ulong uVar1;
  int in_AX;
  uint uVar2;
  int iVar3;
  uint in_CX;
  int iVar4;
  uint uVar5;
  uint uVar6;
  uint in_BX;
  undefined2 unaff_SS;
  undefined2 unaff_DS;
  bool bVar7;
  undefined4 local_e;
  
  uVar2 = 0xffff;
  uVar6 = 0xffff;
  for (iVar4 = 0x20 - (uint)*(byte *)(*(int *)(in_AX + 0x26) + 1); iVar4 != 0; iVar4 = iVar4 + -1) {
    uVar5 = uVar6 & 1;
    uVar6 = uVar6 >> 1;
    uVar2 = (uint)(CONCAT12(uVar5 != 0,uVar2) >> 1);
  }
  for (uVar5 = (uint)*(byte *)(*(int *)(in_AX + 0x26) + 3); uVar5 != 0; uVar5 = uVar5 - 1) {
    bVar7 = (int)uVar2 < 0;
    uVar2 = uVar2 << 1;
    uVar6 = uVar6 << 1 | (uint)bVar7;
  }
  *(uint *)(in_AX + 0x1c) = *(uint *)(in_AX + 0x1c) & ~uVar2;
  *(uint *)(in_AX + 0x1e) = *(uint *)(in_AX + 0x1e) & ~uVar6;
  iVar4 = *(int *)(in_AX + 0x26);
  iVar3 = 0x20 - (uint)*(byte *)(iVar4 + 1);
  local_e = 0xffffffff;
  uVar1 = local_e;
  while( true ) {
    local_e._0_2_ = (uint)uVar1;
    local_e._2_2_ = (uint)(uVar1 >> 0x10);
    if (iVar3 == 0) break;
    local_e = CONCAT22(local_e._2_2_ >> 1,(int)(CONCAT12((uVar1 & 0x10000) != 0,(uint)local_e) >> 1)
                      );
    iVar3 = iVar3 + -1;
    uVar1 = local_e;
  }
  for (uVar2 = (uint)*(byte *)(iVar4 + 2); uVar2 != 0; uVar2 = uVar2 - 1) {
    uVar6 = in_CX & 1;
    in_CX = in_CX >> 1;
    in_BX = (uint)(CONCAT12(uVar6 != 0,in_BX) >> 1);
  }
  local_e._0_2_ = in_BX & (uint)local_e;
  local_e._2_2_ = in_CX & local_e._2_2_;
  for (uVar2 = (uint)*(byte *)(iVar4 + 3); uVar2 != 0; uVar2 = uVar2 - 1) {
    bVar7 = (int)(uint)local_e < 0;
    local_e._0_2_ = (uint)local_e << 1;
    local_e._2_2_ = local_e._2_2_ << 1 | (uint)bVar7;
  }
  *(uint *)(in_AX + 0x1c) = *(uint *)(in_AX + 0x1c) | (uint)local_e;
  *(uint *)(in_AX + 0x1e) = *(uint *)(in_AX + 0x1e) | local_e._2_2_;
  return;
}

