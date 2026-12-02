// rea decompile_all
// name: FUN_00005714
// address: 0x5714
// body: available
// range: 0x5714-0x599d inclusive
// non_contiguous: false
// provider: Ghidra 12.2 (ghidra)
// analysis_profile: b722ba9b533187cab24b8570d037a38800b27dcb998dd0477927ae67009e267f
// limitations: The session serves operations only after Ghidra reports default auto-analysis complete; incomplete analysis does not expose partial results.; Ghidra Program checkpoint mode is disabled: closing discards metadata edits; original executable bytes are unchanged. For stock ELF/PE/Mach-O on Linux/macOS, set REA_GHIDRA_CHECKPOINT_DIR to a private absolute directory before starting REA (restart MCP after changing its startup environment).; Cancelling an active Ghidra request terminates its ephemeral database and discards session annotations. The selected target remains open; the next provider query imports the original artifact again.; Default-space addresses use lowercase 0x-prefixed hexadecimal; other address spaces use <percent-encoded-space>:0x<hex>.; This session uses Ghidra 12.2. The bridge is verified against 12.1.4; other 12.x (>=12.1) builds are accepted and the observed version is reported.; Pseudocode is Ghidra decompiler output, not original source and not text-equivalent to Hopper output.; External functions and functions without an analyzable body return null; other decompiler failures remain explicit.
// pseudocode: provider-specific; not original source


void FUN_00005714(longlong param_1)

{
  char cVar1;
  undefined1 uVar2;
  longlong lVar3;
  ushort *puVar4;
  byte bVar5;
  ushort uVar6;
  byte *pbVar7;
  undefined4 *puVar8;
  ushort uVar9;
  short *psVar10;
  longlong lVar11;
  
  FUN_0000e760((undefined4 *)(param_1 + 0x14c),0,0x184);
  uVar6 = *(ushort *)(param_1 + 0x148);
  uVar9 = uVar6 & 8;
  if (uVar9 == 0) {
    cVar1 = (char)*(undefined2 *)(param_1 + 0xc);
    *(char *)(param_1 + 0x2b8) = cVar1;
    if (cVar1 == '\x13') {
      *(undefined1 *)(param_1 + 0x2b8) = 3;
    }
  }
  else {
    *(undefined1 *)(param_1 + 0x2b8) = 0x13;
  }
  if ((*(ushort *)(param_1 + 8) & 0xec8) == 0) {
    if ((*(byte *)(param_1 + 8) & 2) != 0) {
      if (uVar9 != 0) {
        FUN_00006000(param_1);
      }
      uVar6 = 6;
      *(undefined1 *)(param_1 + 0x2b4) = 4;
      lVar11 = FUN_00007d44(6);
      lVar3 = 0;
      if (lVar11 != 0) {
        lVar3 = lVar11 + 4;
      }
      puVar8 = (undefined4 *)(param_1 + 0x168);
      lVar11 = 7;
      lVar3 = lVar3 - (longlong)puVar8;
      do {
        *puVar8 = *(undefined4 *)(lVar3 + (longlong)puVar8);
        puVar8 = puVar8 + 1;
        lVar11 = lVar11 + -1;
      } while (lVar11 != 0);
      lVar3 = FUN_00007d44(uVar6);
      if (lVar3 == 0) {
        uVar2 = 0;
      }
      else if (*(char *)(lVar3 + 2) == '\x01') {
        uVar2 = 1;
      }
      else {
        uVar2 = *(undefined1 *)(lVar3 + 0x33);
      }
      *(undefined1 *)(param_1 + 0x2b5) = uVar2;
      lVar3 = FUN_00007d44(uVar6);
      if ((lVar3 != 0) && (*(char *)(lVar3 + 2) != '\x01')) {
        *(undefined1 *)(param_1 + 0x131) = *(undefined1 *)(lVar3 + 0x34);
        *(undefined1 *)(param_1 + 0x12a) = *(undefined1 *)(lVar3 + 0x36);
        *(undefined1 *)(param_1 + 0x129) = *(undefined1 *)(lVar3 + 0x35);
        *(undefined1 *)(param_1 + 299) = *(undefined1 *)(lVar3 + 0x37);
      }
      FUN_00009ed0(*(ushort *)(param_1 + 0x16a),*(ushort *)(param_1 + 0x16e));
    }
  }
  else if (((uVar9 == 0) || (FUN_00006000(param_1), (*(byte *)(param_1 + 0x148) & 8) == 0)) ||
          ((*(byte *)(param_1 + 0x12d) & 6) != 2)) {
    *(undefined1 *)(param_1 + 0x2b4) = 2;
    if ((uVar6 & 4) == 0) {
      lVar3 = FUN_00007d44(0x1b);
      bVar5 = *(byte *)(lVar3 + 0x20);
      if (*(char *)(lVar3 + 0x20) == '\0') {
        bVar5 = 0x55;
      }
      puVar4 = FUN_00009c54((ushort)bVar5,'\0');
      puVar8 = (undefined4 *)(param_1 + 0x168);
      lVar11 = 7;
      lVar3 = (longlong)puVar4 - (longlong)puVar8;
      do {
        *puVar8 = *(undefined4 *)(lVar3 + (longlong)puVar8);
        puVar8 = puVar8 + 1;
        lVar11 = lVar11 + -1;
      } while (lVar11 != 0);
      if ((*(char *)(param_1 + 0x2b8) == '\x13') && (uVar9 == 0)) {
        *(undefined1 *)(param_1 + 0x12a) = 4;
        *(undefined1 *)(param_1 + 0x129) = 10;
      }
    }
    else {
      FUN_00005b30(param_1 + 0x28,param_1);
      if (*(char *)(param_1 + 0xa6) != '\0') {
        pbVar7 = (byte *)(param_1 + 0xac);
        if (((*(char *)(param_1 + 0xa8) == '\x02') && (2 < *(byte *)(param_1 + 0xa9))) &&
           (4 < *(byte *)(param_1 + 0xaa))) {
          for (; pbVar7 < (char *)(param_1 + 0xa8) + *(byte *)(param_1 + 0xaa);
              pbVar7 = pbVar7 + (ulonglong)(*pbVar7 & 0x1f) + 1) {
            if ((*pbVar7 & 0xe0) == 0x60) goto LAB_00005813;
          }
          pbVar7 = (byte *)0x0;
LAB_00005813:
          if ((((pbVar7 != (byte *)0x0) && (pbVar7[1] == 3)) && (pbVar7[2] == 0xc)) &&
             (pbVar7[3] == 0)) {
            *(undefined1 *)(param_1 + 0x2b4) = 3;
          }
        }
      }
      for (psVar10 = (short *)(param_1 + 0x168); *psVar10 != 0; psVar10 = psVar10 + 0xe) {
        FUN_00009ed0(psVar10[1],psVar10[3]);
      }
    }
    if (*(char *)(param_1 + 0x2b5) == '\0') {
      *(undefined1 *)(param_1 + 0x2b5) = 2;
    }
  }
  else {
    FUN_00005a7c(param_1);
  }
  return;
}

