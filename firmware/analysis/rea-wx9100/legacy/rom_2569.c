/* Ghidra real-mode pseudocode. ROM offset 0x2569 */

void __cdecl16near FUN_c000_2569(void)

{
  byte bVar1;
  uint in_CX;
  ulong in_EDX;
  undefined4 uVar2;
  undefined2 in_BX;
  uint uVar3;
  
  if ((in_EDX & 0x800000) == 0) {
    in_EDX = in_EDX & 0xffff0000;
  }
  bVar1 = 0;
  FUN_c000_2c45();
  FUN_c000_2c45();
  if ((in_EDX & 0x100000) == 0) {
    in_BX = 0;
  }
  uVar2 = CONCAT22(in_BX,0x1f00);
  do {
    uVar3 = in_CX & 0xff;
    FUN_c000_2899(uVar2,uVar3,(uint)(byte)((char)(in_CX >> 8) - 1) << 8);
    if ((char)(uVar3 >> 8) == '\0') {
      return;
    }
    FUN_c000_2994();
    bVar1 = bVar1 + 1;
  } while (bVar1 < 7);
  return;
}

