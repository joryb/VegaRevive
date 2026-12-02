/* Ghidra real-mode pseudocode. ROM offset 0x3 */

undefined2 __cdecl16far thunk_FUN_c000_02fd(void)

{
  undefined2 in_AX;
  int iVar1;
  undefined1 extraout_AH;
  int iVar2;
  undefined4 in_EDX;
  undefined2 uVar3;
  undefined4 in_EBX;
  
  uVar3 = (undefined2)((ulong)in_EBX >> 8);
  DAT_c000_0008 = 0xc000;
  iVar2 = (int)((ulong)in_EDX >> 8);
  DAT_c000_0014 = in_AX;
  iVar1 = FUN_c000_2bf4();
  if (iVar1 == 0) {
    DAT_c000_0002 = 0;
    return in_AX;
  }
  FUN_c000_2d29();
  FUN_c000_2afe();
  DAT_c000_0296 = iVar2 << 8;
  FUN_c000_11c2();
  FUN_c000_1185();
  FUN_c000_12e2();
  FUN_c000_05fb();
  iVar1 = FUN_c000_282a();
  if (iVar1 != 0) {
    FUN_c000_0391();
    FUN_c000_530a();
    FUN_c000_119a();
    FUN_c000_5365();
  }
  FUN_c000_040d();
  FUN_c000_2b28();
  DAT_c000_8abc =
       CONCAT31(CONCAT21(CONCAT11(extraout_AH,(char)((uint)uVar3 >> 8)),(char)uVar3),0x20);
  FUN_c000_0626();
  FUN_c000_11cc();
  FUN_c000_2d4e();
  return in_AX;
}

