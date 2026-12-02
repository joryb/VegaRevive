/* Ghidra real-mode pseudocode. ROM offset 0x7711 */

uint __cdecl16near FUN_c000_7711(void)

{
  char cVar1;
  undefined2 extraout_DX;
  undefined2 uVar2;
  undefined2 uVar3;
  undefined4 uVar4;
  
  FUN_c000_73ac();
  uVar4 = FUN_c000_73ac();
  uVar2 = (undefined2)((ulong)uVar4 >> 0x10);
  uVar3 = (undefined2)uVar4;
  out(uVar2,0xaa0e);
  out(uVar2,0x550f);
  cVar1 = FUN_c000_73ac();
  uVar2 = extraout_DX;
  if (cVar1 != -0x56) {
    uVar4 = FUN_c000_73ac();
    uVar2 = (undefined2)((ulong)uVar4 >> 0x10);
    if ((char)uVar4 != 'U') {
      return (uint)uVar4 & 0xff00;
    }
  }
  out(uVar2,CONCAT11((char)((uint)uVar3 >> 8),0xe));
  out(uVar2,CONCAT11((char)uVar3,0xf));
  return CONCAT11((char)uVar3,1);
}

