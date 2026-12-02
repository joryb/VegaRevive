/* Ghidra real-mode pseudocode. ROM offset 0x29ac */

void __cdecl16near FUN_c000_29ac(void)

{
  undefined2 uVar1;
  uint uVar2;
  ulong in_EAX;
  ulong uVar3;
  ulong uVar4;
  uint in_CX;
  uint uVar5;
  undefined2 uVar6;
  byte extraout_DH;
  undefined2 uVar7;
  
  uVar6 = (undefined2)((in_EAX & 0xffff) * (ulong)in_CX >> 0x10);
  uVar1 = FUN_c000_2afe();
  out((uint)extraout_DH << 8,0x3b104);
  out(CONCAT11(extraout_DH,4),0);
  out((uint)extraout_DH << 8,0x3b108);
  uVar7 = CONCAT11(extraout_DH,4);
  uVar3 = in(uVar7);
  uVar5 = 0;
  if (CARRY4(CONCAT22(uVar6,uVar1),uVar3)) {
    do {
      uVar4 = in(uVar7);
    } while ((uVar4 & 0x80000000) != 0);
  }
  while ((uVar4 = in(uVar7), uVar4 < CONCAT22(uVar6,uVar1) + uVar3 &&
         (uVar2 = (uint)(uVar4 >> 0x10), uVar5 <= uVar2))) {
    uVar5 = uVar2;
  }
  return;
}

