/* Ghidra real-mode pseudocode. ROM offset 0x2ce5 */

undefined2 __cdecl16near FUN_c000_2ce5(void)

{
  undefined2 uVar1;
  undefined2 extraout_var;
  undefined2 extraout_var_00;
  ulong uVar2;
  byte bVar3;
  byte in_BL;
  
  bVar3 = (in_BL & 3) << 3;
  uVar1 = FUN_c000_2cd1();
  uVar2 = CONCAT22(extraout_var,uVar1);
  if (bVar3 != 0) {
    uVar1 = FUN_c000_2cd1();
    uVar2 = uVar2 >> (bVar3 & 0x1f) | CONCAT22(extraout_var_00,uVar1) << 0x20 - (bVar3 & 0x1f);
  }
  return (int)uVar2;
}

