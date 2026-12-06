
/* WARNING: Removing unreachable block (ram,0x000017a8) */

longlong FUN_000015c4(longlong param_1,longlong param_2,uint *param_3)

{
  longlong lVar1;
  short *psVar2;
  bool bVar3;
  longlong lVar4;
  undefined8 uVar5;
  longlong lVar6;
  longlong unaff_RBX;
  uint *local_res18;
  uint local_res20 [2];
  longlong local_68 [2];
  short local_58;
  ushort local_56;
  
  lVar6 = 0;
  bVar3 = false;
  if ((DAT_0000e7f0 == 0) || (param_2 == DAT_0000e7f0)) {
    local_res18 = param_3;
    if (DAT_0000e7f8 == 0) {
      lVar4 = (**(code **)(DAT_0000e8c8 + 0x118))
                        (param_2,0xc58,local_68,*(undefined8 *)(param_1 + 0x28),param_2,0x10);
      if (-1 < lVar4) {
        lVar4 = (**(code **)(local_68[0] + 0x30))(local_68[0],2,0,0x10,&local_58);
        if ((((-1 < lVar4) && (lVar4 = -0x7ffffffffffffffd, *(longlong *)(local_68[0] + 0x98) != 0))
            && (psVar2 = *(short **)(local_68[0] + 0x98), *(int *)(psVar2 + 2) != 0xef1)) &&
           ((*psVar2 == -0x55ab &&
            (*(int *)((ulonglong)(ushort)psVar2[0xc] + (longlong)psVar2) == 0x52494350)))) {
          lVar1 = (ulonglong)*(ushort *)((ulonglong)(ushort)psVar2[0x24] + 0x20 + (longlong)psVar2)
                  + 4 + (longlong)psVar2;
          if ((lVar1 != 0) && (*(short *)(lVar1 + 0x2c) != 0)) {
            lVar6 = (ulonglong)*(ushort *)(lVar1 + 0x2c) + (longlong)psVar2;
          }
          if ((3 < *(byte *)(lVar6 + 3)) && (bVar3 = false, *(short *)(lVar6 + 4) == 0)) {
            bVar3 = true;
          }
          if (((*(int *)((ulonglong)
                         *(ushort *)((ulonglong)(ushort)psVar2[0x24] + 0xe + (longlong)psVar2) +
                        (longlong)psVar2) == -0x21524111) && (!bVar3)) ||
             ((uVar5 = FUN_000051a0(local_56,local_58,
                                    *(ushort *)
                                     ((ulonglong)(ushort)psVar2[0xc] + 6 + (longlong)psVar2)),
              (char)uVar5 != '\0' && (!bVar3)))) {
            lVar4 = FUN_00003284(&local_res18);
          }
        }
        (**(code **)(DAT_0000e8c8 + 0x120))(param_2,0xc58,*(undefined8 *)(param_1 + 0x28),param_2);
        if (lVar4 == 0) {
          DAT_0000e7f0 = param_2;
        }
      }
    }
    else if ((*(longlong *)(DAT_0000e7e8 + 8) == param_2) &&
            (lVar6 = DAT_0000e7e8, lVar4 = FUN_00003284(&local_res18), lVar4 != -0x7ffffffffffffffe)
            ) {
      FUN_00003114(lVar6,local_res18,local_res20);
    }
  }
  return unaff_RBX;
}

