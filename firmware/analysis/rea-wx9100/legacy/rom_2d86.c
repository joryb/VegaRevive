/* Ghidra real-mode pseudocode. ROM offset 0x2d86 */

undefined2 __cdecl16near FUN_c000_2d86(void)

{
  undefined4 uVar1;
  undefined2 in_DX;
  byte bVar3;
  undefined2 uVar2;
  ulong in_EBX;
  
  bVar3 = (byte)((uint)in_DX >> 8);
  if (in_EBX < 0x100) {
    uVar2 = CONCAT11(bVar3,(char)in_EBX);
  }
  else {
    out((uint)bVar3 << 8,in_EBX);
    uVar2 = CONCAT11(bVar3,4);
  }
  uVar1 = in(uVar2);
  return (int)uVar1;
}

