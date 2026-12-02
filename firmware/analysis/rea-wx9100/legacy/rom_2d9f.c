/* Ghidra real-mode pseudocode. ROM offset 0x2d9f */

void __cdecl16near FUN_c000_2d9f(void)

{
  undefined4 in_EAX;
  undefined2 in_DX;
  byte bVar2;
  undefined2 uVar1;
  ulong in_EBX;
  
  bVar2 = (byte)((uint)in_DX >> 8);
  if (in_EBX < 0x100) {
    uVar1 = CONCAT11(bVar2,(char)in_EBX);
  }
  else {
    out((uint)bVar2 << 8,in_EBX);
    uVar1 = CONCAT11(bVar2,4);
  }
  out(uVar1,in_EAX);
  return;
}

