// rea decompile_all
// name: FUN_0000711c
// address: 0x711c
// body: available
// range: 0x711c-0x732d inclusive
// non_contiguous: false
// provider: Ghidra 12.2 (ghidra)
// analysis_profile: b722ba9b533187cab24b8570d037a38800b27dcb998dd0477927ae67009e267f
// limitations: The session serves operations only after Ghidra reports default auto-analysis complete; incomplete analysis does not expose partial results.; Ghidra Program checkpoint mode is disabled: closing discards metadata edits; original executable bytes are unchanged. For stock ELF/PE/Mach-O on Linux/macOS, set REA_GHIDRA_CHECKPOINT_DIR to a private absolute directory before starting REA (restart MCP after changing its startup environment).; Cancelling an active Ghidra request terminates its ephemeral database and discards session annotations. The selected target remains open; the next provider query imports the original artifact again.; Default-space addresses use lowercase 0x-prefixed hexadecimal; other address spaces use <percent-encoded-space>:0x<hex>.; This session uses Ghidra 12.2. The bridge is verified against 12.1.4; other 12.x (>=12.1) builds are accepted and the observed version is reported.; Pseudocode is Ghidra decompiler output, not original source and not text-equivalent to Hopper output.; External functions and functions without an analyzable body return null; other decompiler failures remain explicit.
// pseudocode: provider-specific; not original source


void FUN_0000711c(undefined2 *param_1,char param_2)

{
  ushort uVar1;
  byte bVar2;
  undefined4 uVar3;
  uint uVar4;
  char *pcVar5;
  longlong lVar6;
  byte bVar7;
  int local_28;
  uint local_24 [3];
  int local_18;
  undefined1 local_14;
  undefined1 local_13;
  
  *(char *)((longlong)param_1 + 9) = param_2;
  if (param_2 != '\x10') {
    pcVar5 = (char *)0x0;
LAB_000071a2:
    while (pcVar5 = FUN_000043a0((longlong)pcVar5), pcVar5 != (char *)0x0) {
      bVar7 = pcVar5[4];
      uVar1 = *(ushort *)(pcVar5 + 8);
      uVar3 = FUN_000075c0(3);
      if (((ushort)uVar3 & uVar1 & 0xfff) == 0) goto code_r0x0000716d;
      if (bVar7 == 3) goto LAB_00007193;
    }
    uVar4 = FUN_000075c0(6);
    FUN_00007604(6,uVar4 & 0xffffffef);
    FUN_00007578();
    bVar7 = 0;
    while( true ) {
      lVar6 = FUN_00007d44(0x1b);
      if (*(byte *)(lVar6 + 2) < 4) {
        bVar2 = 2;
      }
      else {
        bVar2 = *(byte *)(lVar6 + 0x2b);
      }
      if (bVar2 <= bVar7) break;
      pcVar5 = (char *)0x0;
      do {
        pcVar5 = FUN_00004354(pcVar5);
        if (pcVar5 == (char *)0x0) break;
      } while (pcVar5[0x2d4] != bVar7);
      FUN_0000a434(param_1,bVar7,(longlong)pcVar5);
      bVar7 = bVar7 + 1;
    }
    if ((*(byte *)((longlong)param_1 + 9) & 0x20) != 0) {
      return;
    }
    if ((*(byte *)((longlong)param_1 + 9) & 0x40) == 0) {
      local_28 = 0;
      FUN_0000e760(local_24,0,0x14);
      local_14 = 0;
      FUN_0000840c(&local_28,local_24);
      local_18 = (uint)(ushort)param_1[10] << 0x10;
      local_28 = local_28 + 0x1700;
      local_13 = 0;
      FUN_0000a3ec(0x1700,0);
      FUN_0000a2d4(&local_28,'\0');
    }
  }
  pcVar5 = (char *)0x0;
  while (pcVar5 = FUN_00004354(pcVar5), pcVar5 != (char *)0x0) {
    uVar4 = FUN_000075c0(6);
    if (((uVar4 >> 6 & 1) == 0) ||
       (((*(ushort *)(pcVar5 + 0xc) & 0xff) != 0x14 && ((*(ushort *)(pcVar5 + 0xc) & 0xff) != 0xe)))
       ) {
      FUN_0000a620((longlong)pcVar5);
      pcVar5[4] = '\x01';
    }
    else {
      pcVar5[0x34d] = pcVar5[0x34c];
      pcVar5[0x2d5] = pcVar5[0x2d4];
      FUN_0000a770((longlong)pcVar5);
      pcVar5[4] = '\0';
    }
  }
  FUN_0000a3ec(0x16f0,0);
  pcVar5 = (char *)0x0;
  while (pcVar5 = FUN_00004354(pcVar5), pcVar5 != (char *)0x0) {
    FUN_000094d0(0,pcVar5[0x2d4]);
  }
  return;
code_r0x0000716d:
  if ((bVar7 & 1) != 0) {
    pcVar5[0x34d] = pcVar5[0x34c];
    pcVar5[0x2d5] = pcVar5[0x2d4];
LAB_00007193:
    FUN_0000a770((longlong)pcVar5);
    pcVar5[4] = '\0';
  }
  goto LAB_000071a2;
}

