// rea decompile_all
// name: FUN_00002e24
// address: 0x2e24
// body: available
// range: 0x2e24-0x3112 inclusive
// non_contiguous: false
// provider: Ghidra 12.2 (ghidra)
// analysis_profile: b722ba9b533187cab24b8570d037a38800b27dcb998dd0477927ae67009e267f
// limitations: The session serves operations only after Ghidra reports default auto-analysis complete; incomplete analysis does not expose partial results.; Ghidra Program checkpoint mode is disabled: closing discards metadata edits; original executable bytes are unchanged. For stock ELF/PE/Mach-O on Linux/macOS, set REA_GHIDRA_CHECKPOINT_DIR to a private absolute directory before starting REA (restart MCP after changing its startup environment).; Cancelling an active Ghidra request terminates its ephemeral database and discards session annotations. The selected target remains open; the next provider query imports the original artifact again.; Default-space addresses use lowercase 0x-prefixed hexadecimal; other address spaces use <percent-encoded-space>:0x<hex>.; This session uses Ghidra 12.2. The bridge is verified against 12.1.4; other 12.x (>=12.1) builds are accepted and the observed version is reported.; Pseudocode is Ghidra decompiler output, not original source and not text-equivalent to Hopper output.; External functions and functions without an analyzable body return null; other decompiler failures remain explicit.
// pseudocode: provider-specific; not original source


void FUN_00002e24(longlong param_1)

{
  char cVar1;
  ushort uVar2;
  ushort uVar3;
  undefined4 uVar4;
  char *pcVar5;
  longlong lVar6;
  byte bVar7;
  short *psVar8;
  short sVar9;
  undefined4 *puVar10;
  char cVar11;
  ulonglong uVar12;
  ushort local_118;
  undefined1 local_116 [6];
  longlong local_110;
  undefined2 local_108;
  undefined1 local_106;
  undefined1 local_105;
  undefined8 local_100;
  undefined2 local_f8;
  undefined1 local_f6;
  undefined1 local_f5;
  undefined8 local_f0;
  undefined2 local_e8;
  undefined1 local_e6;
  undefined1 local_e5;
  undefined8 local_e0;
  undefined2 local_d8;
  undefined1 local_d6;
  undefined1 local_d5;
  undefined8 local_d0;
  undefined2 local_c8;
  undefined1 local_c6;
  undefined1 local_c5;
  undefined8 local_c0;
  undefined2 local_b8;
  undefined1 local_b6;
  undefined1 local_b5;
  undefined8 local_b0;
  undefined2 local_a8;
  undefined1 local_a6;
  undefined1 local_a5;
  undefined8 local_a0;
  char local_98 [8];
  char local_90 [16];
  undefined8 local_80;
  undefined1 local_78;
  undefined8 local_70;
  undefined1 local_68;
  undefined8 local_60;
  undefined1 local_58;
  undefined8 local_50;
  undefined1 local_48;
  undefined8 local_40;
  undefined1 local_38;
  undefined8 local_30;
  undefined1 local_28;
  undefined8 local_20;
  
  local_98[0] = '\x03';
  local_116[0] = 3;
  local_116[1] = 1;
  local_110 = 0xe30;
  local_118 = 8;
  local_108 = 0x80;
  local_106 = 3;
  local_100 = 0xe40;
  local_f6 = 3;
  local_f8 = 0x200;
  local_f5 = 3;
  local_f0 = 0xe50;
  local_e6 = 3;
  local_e8 = 0x400;
  local_e5 = 4;
  local_e0 = 0xe60;
  local_d6 = 3;
  local_d5 = 5;
  local_c6 = 3;
  local_c5 = 6;
  local_d8 = 0x800;
  local_d0 = 0xe70;
  local_105 = 2;
  local_c8 = 0x40;
  local_c0 = 0xe80;
  local_b8 = 2;
  local_b6 = 4;
  local_b5 = 1;
  local_b0 = 0xe90;
  local_a8 = 0;
  local_90[0] = -0x60;
  local_90[1] = '\x0e';
  local_90[2] = '\0';
  local_90[3] = '\0';
  local_90[4] = '\0';
  local_90[5] = '\0';
  local_90[6] = '\0';
  local_90[7] = '\0';
  local_90[8] = 4;
  local_80 = 0xea0;
  local_a6 = 0;
  local_a5 = 0;
  local_70 = 0xeb0;
  local_60 = 0xeb0;
  local_50 = 0xec0;
  local_a0 = 0;
  local_40 = 0xecc;
  local_78 = 0xc;
  local_68 = 0xd;
  local_58 = 0xe;
  local_48 = 0x13;
  local_30 = 0xed8;
  local_38 = 0x14;
  local_28 = 0;
  local_20 = 0;
  uVar2 = FUN_000043d4(0);
  *(undefined1 *)(param_1 + 0x10e) = 0;
  if (uVar2 == 0) {
    return;
  }
  puVar10 = (undefined4 *)(param_1 + 0x200);
  do {
    *(ushort *)(puVar10 + -1) = uVar2;
    uVar4 = FUN_0000467c(uVar2);
    *puVar10 = uVar4;
    pcVar5 = FUN_00004298(uVar2);
    if (pcVar5 == (char *)0x0) {
      cVar11 = '\0';
    }
    else {
      cVar11 = pcVar5[0xc];
    }
    bVar7 = 0;
    uVar3 = 8;
    while (uVar3 != uVar2) {
      bVar7 = bVar7 + 1;
      uVar3 = *(ushort *)(local_116 + (ulonglong)bVar7 * 0x10 + -2);
      if (uVar3 == 0) goto LAB_0000306e;
    }
    uVar12 = (ulonglong)bVar7;
    *(undefined1 *)((longlong)puVar10 + -5) = local_116[uVar12 * 0x10];
    *(undefined1 *)((longlong)puVar10 + -6) = local_116[uVar12 * 0x10 + 1];
    psVar8 = (short *)(puVar10 + -10);
    sVar9 = **(short **)(local_116 + uVar12 * 0x10 + 6);
    if (sVar9 != 0) {
      lVar6 = *(longlong *)(local_116 + uVar12 * 0x10 + 6) - (longlong)psVar8;
      do {
        *psVar8 = sVar9;
        psVar8 = psVar8 + 1;
        sVar9 = *(short *)(lVar6 + (longlong)psVar8);
      } while (sVar9 != 0);
    }
    *psVar8 = 0;
LAB_0000306e:
    *(undefined1 *)(puVar10 + -0x1c) = 2;
    *(undefined1 *)((longlong)puVar10 + -0x6f) = 3;
    *(undefined2 *)((longlong)puVar10 + -0x6e) = 8;
    cVar1 = '\x03';
    puVar10[-0x1b] =
         (*(byte *)((longlong)puVar10 + -5) & 0xf) << 8 |
         *(byte *)((longlong)puVar10 + -6) - 1 & 0xf | 0x80010000;
    bVar7 = 0;
    do {
      if (cVar1 == cVar11) {
        FUN_0000d390((short *)(puVar10 + -10),*(short **)(local_98 + (ulonglong)bVar7 * 0x10 + 8));
        break;
      }
      bVar7 = bVar7 + 1;
      cVar1 = local_98[(ulonglong)bVar7 * 0x10];
    } while (cVar1 != '\0');
    *(longlong *)(puVar10 + -0xe) = param_1;
    uVar2 = FUN_000043d4(uVar2);
    *(char *)(param_1 + 0x10e) = *(char *)(param_1 + 0x10e) + '\x01';
    puVar10 = puVar10 + 0x26;
    if (uVar2 == 0) {
      return;
    }
  } while( true );
}

