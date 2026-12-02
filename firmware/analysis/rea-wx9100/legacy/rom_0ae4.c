/* Ghidra real-mode pseudocode. ROM offset 0xae4 */

void __cdecl16near FUN_c000_0ae4(void)

{
  uint uVar1;
  ulong in_ECX;
  
  while( true ) {
    uVar1 = (uint)in_ECX;
    FUN_c000_0b2f();
    in_ECX = (ulong)uVar1;
    if (uVar1 == 0) break;
    FUN_c000_194b();
  }
  return;
}

