// rea decompile_all
// name: FUN_0000844c
// address: 0x844c
// body: available
// range: 0x844c-0x8678 inclusive
// non_contiguous: false
// provider: Ghidra 12.2 (ghidra)
// analysis_profile: b722ba9b533187cab24b8570d037a38800b27dcb998dd0477927ae67009e267f
// limitations: The session serves operations only after Ghidra reports default auto-analysis complete; incomplete analysis does not expose partial results.; Ghidra Program checkpoint mode is disabled: closing discards metadata edits; original executable bytes are unchanged. For stock ELF/PE/Mach-O on Linux/macOS, set REA_GHIDRA_CHECKPOINT_DIR to a private absolute directory before starting REA (restart MCP after changing its startup environment).; Cancelling an active Ghidra request terminates its ephemeral database and discards session annotations. The selected target remains open; the next provider query imports the original artifact again.; Default-space addresses use lowercase 0x-prefixed hexadecimal; other address spaces use <percent-encoded-space>:0x<hex>.; This session uses Ghidra 12.2. The bridge is verified against 12.1.4; other 12.x (>=12.1) builds are accepted and the observed version is reported.; Pseudocode is Ghidra decompiler output, not original source and not text-equivalent to Hopper output.; External functions and functions without an analyzable body return null; other decompiler failures remain explicit.
// pseudocode: provider-specific; not original source


void FUN_0000844c(void)

{
  uint uVar1;
  uint *puVar2;
  longlong lVar3;
  longlong lVar4;
  char *pcVar5;
  int iVar6;
  ushort uVar7;
  uint *puVar8;
  short sVar9;
  ushort uVar10;
  ushort uVar11;
  undefined1 uVar12;
  undefined2 uVar13;
  ulonglong uVar14;
  
  puVar2 = (uint *)FUN_00007d44(0x1e);
  if ((puVar2 != (uint *)0x0) && (10 < *(byte *)((longlong)puVar2 + 3))) {
    lVar3 = FUN_00007d44(0xb);
    if (lVar3 == 0) {
      sVar9 = 0;
    }
    else {
      sVar9 = *(short *)(lVar3 + 8) << 10;
    }
    uVar10 = sVar9 - 0x800;
    uVar1 = FUN_0000a350(uVar10);
    if (*puVar2 == uVar1) {
      puVar8 = puVar2;
      lVar3 = 0x100;
      do {
        lVar4 = lVar3;
        uVar1 = FUN_0000a350(uVar10);
        uVar10 = uVar10 + 4;
        *puVar8 = uVar1;
        puVar8 = puVar8 + 1;
        lVar3 = lVar4 + -1;
      } while (lVar3 != 0);
      uVar10 = (short)lVar4 + 0xe;
      lVar3 = FUN_00007d44(uVar10);
      if (lVar3 != 0) {
        uVar7 = 0;
        uVar14 = 0;
        uVar11 = sVar9 - 0x400;
        do {
          uVar1 = FUN_0000a350(uVar11);
          uVar7 = uVar7 + 1;
          uVar11 = uVar11 + (uVar10 - 0xb);
          *(uint *)(lVar3 + uVar14 * 4) = uVar1;
          uVar14 = (ulonglong)uVar7;
        } while (uVar14 < 0x100);
      }
    }
    pcVar5 = (char *)0x0;
    lVar3 = FUN_00007d44(8);
    if (lVar3 != 0) {
      *(short *)(lVar3 + 0xc) = (short)puVar2[5];
    }
    iVar6 = 6;
    lVar3 = FUN_00007d44(6);
    if (lVar3 != 0) {
      uVar12 = *(undefined1 *)((longlong)puVar2 + 0x33);
      lVar4 = FUN_00007d44((ushort)iVar6);
      uVar13 = (undefined2)(iVar6 + -4);
      if ((lVar4 != 0) && ((byte)(iVar6 + -4) <= *(byte *)(lVar4 + 2))) {
        uVar1 = puVar2[10];
        *(undefined1 *)(lVar4 + 0x38) = uVar12;
        *(short *)(lVar4 + 0x20) = (short)uVar1;
      }
      if ((*(byte *)((longlong)puVar2 + 0x26) & 8) != 0) {
        lVar4 = FUN_00007d44((ushort)iVar6);
        if ((*(byte *)((longlong)puVar2 + 0x26) & 1) == 0) {
          if (lVar4 != 0) {
            *(undefined2 *)(lVar4 + 0x24) = 0;
          }
        }
        else if (lVar4 != 0) {
          *(undefined2 *)(lVar4 + 0x24) = uVar13;
        }
      }
      *(undefined1 *)(lVar3 + 0x3b) = *(undefined1 *)((longlong)puVar2 + 0xbf);
      FUN_000086e4((char)puVar2[0xb],*(char *)((longlong)puVar2 + 0x2d),
                   *(char *)((longlong)puVar2 + 0x2e),*(char *)((longlong)puVar2 + 0x2f),
                   (char)puVar2[0xc],*(char *)((longlong)puVar2 + 0x31),
                   *(char *)((longlong)puVar2 + 0x32));
      *(short *)(lVar3 + 0x28) = (short)puVar2[6];
    }
    lVar3 = FUN_00007d44(0x1b);
    if (lVar3 != 0) {
      FUN_000080f8('\x04',(short)puVar2[8],*(undefined2 *)((longlong)puVar2 + 0x22));
      FUN_000080f8('\x05',(short)puVar2[7],*(undefined2 *)((longlong)puVar2 + 0x1e));
      *(undefined1 *)(lVar3 + 0x2f) = *(undefined1 *)((longlong)puVar2 + 0xbe);
    }
    lVar3 = FUN_00007794(0x7104);
    if (lVar3 != 0) {
      pcVar5 = FUN_00007704(*(ushort *)(lVar3 + 2),'\t');
    }
    if (pcVar5 != (char *)0x0) {
      pcVar5[4] = *(char *)((longlong)puVar2 + 0xbd);
    }
  }
  return;
}

