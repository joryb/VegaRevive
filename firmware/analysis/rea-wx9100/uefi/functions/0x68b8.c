// rea decompile_all
// name: FUN_000068b8
// address: 0x68b8
// body: available
// range: 0x68b8-0x6ab8 inclusive
// non_contiguous: false
// provider: Ghidra 12.2 (ghidra)
// analysis_profile: b722ba9b533187cab24b8570d037a38800b27dcb998dd0477927ae67009e267f
// limitations: The session serves operations only after Ghidra reports default auto-analysis complete; incomplete analysis does not expose partial results.; Ghidra Program checkpoint mode is disabled: closing discards metadata edits; original executable bytes are unchanged. For stock ELF/PE/Mach-O on Linux/macOS, set REA_GHIDRA_CHECKPOINT_DIR to a private absolute directory before starting REA (restart MCP after changing its startup environment).; Cancelling an active Ghidra request terminates its ephemeral database and discards session annotations. The selected target remains open; the next provider query imports the original artifact again.; Default-space addresses use lowercase 0x-prefixed hexadecimal; other address spaces use <percent-encoded-space>:0x<hex>.; This session uses Ghidra 12.2. The bridge is verified against 12.1.4; other 12.x (>=12.1) builds are accepted and the observed version is reported.; Pseudocode is Ghidra decompiler output, not original source and not text-equivalent to Hopper output.; External functions and functions without an analyzable body return null; other decompiler failures remain explicit.
// pseudocode: provider-specific; not original source


undefined4 * FUN_000068b8(longlong param_1)

{
  short *psVar1;
  longlong lVar2;
  char cVar3;
  longlong lVar4;
  undefined4 *puVar5;
  ulonglong uVar6;
  ulonglong uVar7;
  char cVar8;
  ulonglong uVar9;
  uint uVar10;
  undefined4 local_res8 [2];
  undefined4 local_res10 [2];
  undefined4 local_res18 [2];
  undefined1 local_res20 [8];
  undefined2 local_68;
  undefined2 local_66;
  
  lVar4 = (**(code **)(param_1 + 0x70))(param_1,local_res20,local_res8,local_res10,local_res18);
  cVar8 = '\0';
  if ((lVar4 < 0) || (lVar4 = (**(code **)(param_1 + 0x30))(param_1,2,0,0x10,&local_68), lVar4 < 0))
  {
    puVar5 = (undefined4 *)0x0;
  }
  else {
    lVar4 = *(longlong *)(param_1 + 0x98);
    uVar6 = (ulonglong)*(byte *)(lVar4 + 2);
    uVar9 = uVar6 * 0x200;
    uVar10 = (int)uVar9 + 0x84;
    puVar5 = (undefined4 *)FUN_0000e2ec(4,(ulonglong)uVar10);
    lVar2 = DAT_0000e8a8;
    if (puVar5 != (undefined4 *)0x0) {
      *puVar5 = 0x54434656;
      puVar5[1] = uVar10;
      *(undefined1 *)(puVar5 + 2) = 1;
      if (lVar2 != 0) {
        (**(code **)(DAT_0000e8c8 + 0x160))((longlong)puVar5 + 10,lVar2,6);
      }
      if (DAT_0000e8b0 != 0) {
        (**(code **)(DAT_0000e8c8 + 0x160))(puVar5 + 4,DAT_0000e8b0,8);
      }
      puVar5[6] = 1;
      puVar5[7] = 0x444d41;
      puVar5[8] = 0x31504f47;
      puVar5[0xd] = 0x4c;
      *(undefined8 *)(puVar5 + 9) = 0x49cfc6bd5da39b32;
      *(undefined8 *)(puVar5 + 0xb) = 0xa779cd2ee4e8a695;
      puVar5[0x18] = 1;
      puVar5[0x13] = local_res8[0];
      puVar5[0x14] = local_res10[0];
      puVar5[0x19] = (int)uVar9;
      puVar5[0x15] = local_res18[0];
      psVar1 = (short *)(puVar5 + 0x1a);
      *(undefined2 *)(puVar5 + 0x16) = local_68;
      *(undefined2 *)((longlong)puVar5 + 0x5a) = local_66;
      (**(code **)(DAT_0000e8c8 + 0x160))(psVar1,lVar4,uVar9);
      if ((((psVar1 != (short *)0x0) &&
           (lVar4 = (ulonglong)
                    *(ushort *)((ulonglong)*(ushort *)(puVar5 + 0x2c) + 0x20 + (longlong)psVar1) + 4
                    + (longlong)psVar1, lVar4 != 0)) && (*(short *)(lVar4 + 0x16) != 0)) &&
         (lVar4 = (ulonglong)*(ushort *)(lVar4 + 0x16) + (longlong)psVar1, lVar4 != 0)) {
        *(undefined4 *)(lVar4 + 4) = 0;
        *(undefined2 *)(lVar4 + 8) = 0;
      }
      if ((*psVar1 == -0x55ab) &&
         (*(int *)((ulonglong)*(ushort *)(puVar5 + 0x20) + 0x68 + (longlong)puVar5) == 0x52494350))
      {
        *(undefined2 *)((ulonglong)*(ushort *)(puVar5 + 0x20) + 0x6e + (longlong)puVar5) = local_66;
      }
      *(undefined1 *)((longlong)puVar5 + 0x89) = 0;
      cVar3 = '\0';
      uVar7 = 0;
      if (uVar6 != 0) {
        do {
          cVar3 = cVar3 + *(char *)((longlong)psVar1 + uVar7);
          uVar7 = uVar7 + 1;
        } while (uVar7 < uVar9);
      }
      *(char *)((longlong)puVar5 + 0x89) = -cVar3;
      uVar6 = 0;
      if (puVar5[1] != 0) {
        do {
          cVar8 = cVar8 + *(char *)(uVar6 + (longlong)puVar5);
          uVar6 = uVar6 + 1;
        } while (uVar6 < (uint)puVar5[1]);
      }
      *(char *)((longlong)puVar5 + 9) = -cVar8;
    }
  }
  return puVar5;
}

