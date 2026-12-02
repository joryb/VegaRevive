/* Ghidra real-mode pseudocode. ROM offset 0x47bb */

void __cdecl16near FUN_c000_47bb(void)

{
  uint in_AX;
  
  (*(code *)*(undefined2 *)((in_AX >> 8) * 2 + 0x47cc))();
  return;
}

