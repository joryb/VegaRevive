/* Ghidra real-mode pseudocode. ROM offset 0x248c */

void __cdecl16near FUN_c000_248c(void)

{
  undefined2 in_CX;
  undefined1 uVar1;
  undefined4 in_EDX;
  undefined1 uVar2;
  
  if ((char)in_CX == '\x04') {
    uVar2 = 0;
  }
  else {
    FUN_c000_1080();
    uVar2 = FUN_c000_251e();
    FUN_c000_1100(uVar2);
    if ((char)in_CX == '\x01') {
      FUN_c000_10bc();
      uVar1 = (undefined1)((uint)in_CX >> 8);
      FUN_c000_109a();
      FUN_c000_10cb();
      FUN_c000_103e();
      FUN_c000_2501(in_CX,uVar2,(char)((uint)in_CX >> 8),in_EDX,uVar1);
    }
    else if ((char)in_CX == '\v') {
      FUN_c000_2ce5();
    }
  }
  FUN_c000_2899(uVar2);
  return;
}

