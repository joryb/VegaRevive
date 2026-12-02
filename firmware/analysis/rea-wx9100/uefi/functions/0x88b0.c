// rea decompile_all
// name: FUN_000088b0
// address: 0x88b0
// body: available
// range: 0x88b0-0x8b09 inclusive
// non_contiguous: false
// provider: Ghidra 12.2 (ghidra)
// analysis_profile: b722ba9b533187cab24b8570d037a38800b27dcb998dd0477927ae67009e267f
// limitations: The session serves operations only after Ghidra reports default auto-analysis complete; incomplete analysis does not expose partial results.; Ghidra Program checkpoint mode is disabled: closing discards metadata edits; original executable bytes are unchanged. For stock ELF/PE/Mach-O on Linux/macOS, set REA_GHIDRA_CHECKPOINT_DIR to a private absolute directory before starting REA (restart MCP after changing its startup environment).; Cancelling an active Ghidra request terminates its ephemeral database and discards session annotations. The selected target remains open; the next provider query imports the original artifact again.; Default-space addresses use lowercase 0x-prefixed hexadecimal; other address spaces use <percent-encoded-space>:0x<hex>.; This session uses Ghidra 12.2. The bridge is verified against 12.1.4; other 12.x (>=12.1) builds are accepted and the observed version is reported.; Pseudocode is Ghidra decompiler output, not original source and not text-equivalent to Hopper output.; External functions and functions without an analyzable body return null; other decompiler failures remain explicit.
// pseudocode: provider-specific; not original source


longlong FUN_000088b0(longlong param_1,uint param_2)

{
  longlong lVar1;
  ushort uVar2;
  uint uVar3;
  ulonglong uVar4;
  undefined8 uVar5;
  ulonglong uVar6;
  longlong lVar7;
  char cVar8;
  int local_res8 [2];
  undefined1 local_res10;
  undefined1 local_res11;
  undefined1 local_res12;
  undefined1 local_res13;
  uint local_res18 [4];
  ushort local_58 [3];
  byte bStack_52;
  byte bStack_51;
  byte bStack_50;
  undefined8 local_4e;
  undefined8 local_46;
  undefined4 local_3e;
  undefined2 local_3a;
  
  local_58[0] = 0;
  stack0xffffffffffffffaa = 0;
  local_4e = 0;
  local_46 = 0;
  lVar7 = -0x7ffffffffffffffd;
  local_res18[0] = 0;
  local_3e = 0;
  local_3a = 0;
  uVar4 = FUN_00008288();
  uVar6 = uVar4 & 0xffffffff;
  FUN_0000a3ec(0x1714,(uint)uVar4);
  if (param_2 < **(uint **)(param_1 + 0x18)) {
    cVar8 = '\0';
    if (*(char *)(param_1 + 0xa2) == '\0') {
      cVar8 = '\0';
      if (*(int *)(param_1 + 0x74) == -1) {
        cVar8 = '@';
      }
    }
    uVar5 = FUN_00009d30(*(ushort *)(*(longlong *)(param_1 + 0x68) + (ulonglong)param_2 * 2),
                         CONCAT71((int7)(uVar6 >> 8),2),local_58);
    if ((char)uVar5 != '\0') {
      local_res8[0] = 0;
      uVar2 = FUN_00007068(local_58,local_res8);
      if (uVar2 != 0) {
        FUN_00003888(uVar2,(short *)local_58);
        uVar3 = FUN_000075c0(7);
        FUN_00007604(7,uVar3 & 0xfe00 |
                       (((uint)(ushort)local_4e << 0xc | (uint)bStack_51) << 2 | (uint)bStack_52) <<
                       2 | (uint)bStack_50);
        FUN_0000711c(local_58,cVar8);
        *(uint *)(param_1 + 0x74) = param_2;
        FUN_0000e790((undefined4 *)(param_1 + 0x78),(undefined4 *)local_58,0x20);
        lVar7 = 0;
      }
    }
    *(uint *)(param_1 + 0xe0) =
         (uint)*(ushort *)(param_1 + 0x7c) - (uint)*(ushort *)(param_1 + 0x78);
    if (-1 < lVar7) {
      *(uint *)(*(longlong *)(param_1 + 0x18) + 4) = param_2;
      FUN_00009324(*(undefined4 **)(*(longlong *)(param_1 + 0x18) + 8),param_1 + -0x28,
                   (ulonglong)param_2,local_58);
      *(undefined8 *)(*(longlong *)(param_1 + 0x18) + 0x18) = 0;
      lVar1 = *(longlong *)(*(longlong *)(param_1 + 0x18) + 8);
      *(ulonglong *)(*(longlong *)(param_1 + 0x18) + 0x20) =
           (ulonglong)(uint)(*(int *)(lVar1 + 0x20) * *(int *)(lVar1 + 8)) << 2;
      if (*(longlong *)(*(longlong *)(param_1 + 0x18) + 0x20) != 0) {
        *(undefined8 *)(*(longlong *)(param_1 + 0x18) + 0x18) = *(undefined8 *)(param_1 + 200);
      }
      FUN_00005234(7);
    }
    FUN_00005104(1,local_res18);
    if (cVar8 != '\0') {
      local_res10 = 0xff;
      local_res11 = 0;
      local_res12 = 0;
      local_res13 = 0;
      lVar1 = *(longlong *)(*(longlong *)(param_1 + 0x18) + 8);
      (**(code **)(param_1 + 0x10))
                (param_1,&local_res10,0,0,0,200,100,*(int *)(lVar1 + 4) + -400,
                 *(int *)(lVar1 + 8) + -200,0);
      (**(code **)(DAT_0000e8c8 + 0xf8))(4000000);
    }
  }
  return lVar7;
}

