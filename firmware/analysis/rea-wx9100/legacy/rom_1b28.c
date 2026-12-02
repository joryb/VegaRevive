/* Ghidra real-mode pseudocode. ROM offset 0x1b28 */

uint __cdecl16near FUN_c000_1b28(void)

{
  byte bVar1;
  uint uVar2;
  undefined2 uVar3;
  ulong uVar4;
  undefined2 extraout_var;
  undefined4 in_ECX;
  long lVar5;
  int iVar7;
  ulong uVar6;
  int in_DX;
  char in_BL;
  uint uVar8;
  char cVar9;
  int unaff_SI;
  undefined1 uVar10;
  bool bVar11;
  
  cVar9 = (char)((ulong)in_ECX >> 8);
  FUN_c000_2610();
  uVar2 = FUN_c000_108b();
  if (in_DX != 0) {
    uVar2 = FUN_c000_238e();
  }
  uVar4 = (ulong)uVar2;
  if (cVar9 == '\x01') {
    FUN_c000_10bc();
    cVar9 = (char)((uint)(unaff_SI + 0x28) >> 8);
    uVar2 = FUN_c000_253e();
    if (cVar9 != '\x01') {
      cVar9 = (char)((uint)(unaff_SI + 0x28) >> 8);
      uVar2 = FUN_c000_253e();
      uVar4 = (ulong)uVar2;
      if (cVar9 != '\x01') goto LAB_c000_1c35;
    }
LAB_c000_1c32:
    return uVar2 & 0xff00;
  }
  if (cVar9 == '\x02') {
    FUN_c000_1afb();
    uVar2 = FUN_c000_266f();
    uVar4 = (ulong)uVar2;
    if ((char)uVar2 != '\0') {
      uVar2 = FUN_c000_1c38();
      uVar4 = (ulong)uVar2;
      if (in_BL == '\0') {
        uVar2 = FUN_c000_2ce5();
        if ((uVar2 & 1) != 0) {
          FUN_c000_1eec();
        }
        FUN_c000_108b();
        lVar5 = 0;
        uVar10 = 1;
        FUN_c000_10bc();
        do {
          while( true ) {
            iVar7 = (int)((ulong)lVar5 >> 0x10);
            uVar2 = FUN_c000_2569();
            uVar4 = (ulong)uVar2;
            if (!(bool)uVar10) goto LAB_c000_1c35;
            cVar9 = 'P';
            FUN_c000_108b(0x150);
            if ((cVar9 == '\"') || (bVar1 = FUN_c000_2ce5(), (bVar1 & 6) == 2)) {
            }
            uVar8 = unaff_SI + 0x28 + iVar7;
            bVar11 = uVar8 == 0;
            uVar2 = FUN_c000_2569();
            uVar4 = (ulong)uVar2;
            if (!bVar11) goto LAB_c000_1c35;
            uVar6 = (ulong)(iVar7 + (uVar8 >> 8)) << 0x10;
            bVar11 = true;
            uVar2 = FUN_c000_2569();
            uVar4 = (ulong)uVar2;
            if (!bVar11) goto LAB_c000_1c35;
            uVar4 = uVar6 >> 0x10;
            uVar2 = (uint)(uVar6 >> 0x10);
            lVar5 = uVar4 << 0x10;
            if (uVar2 == 0) goto LAB_c000_1c35;
            if (uVar2 == 0x10) break;
            uVar10 = uVar2 == 0x80;
            if (0x7f < uVar2) goto LAB_c000_1c32;
          }
          uVar3 = FUN_c000_2ce5();
          uVar10 = 0;
        } while (CONCAT22(extraout_var,uVar3) != 0);
        uVar4 = 0;
      }
    }
  }
LAB_c000_1c35:
  return (uint)CONCAT31((int3)(uVar4 >> 8),1);
}

