// rea decompile_all
// name: FUN_0000ac1c
// address: 0xac1c
// body: available
// range: 0xac1c-0xb1c1 inclusive
// non_contiguous: false
// provider: Ghidra 12.2 (ghidra)
// analysis_profile: b722ba9b533187cab24b8570d037a38800b27dcb998dd0477927ae67009e267f
// limitations: The session serves operations only after Ghidra reports default auto-analysis complete; incomplete analysis does not expose partial results.; Ghidra Program checkpoint mode is disabled: closing discards metadata edits; original executable bytes are unchanged. For stock ELF/PE/Mach-O on Linux/macOS, set REA_GHIDRA_CHECKPOINT_DIR to a private absolute directory before starting REA (restart MCP after changing its startup environment).; Cancelling an active Ghidra request terminates its ephemeral database and discards session annotations. The selected target remains open; the next provider query imports the original artifact again.; Default-space addresses use lowercase 0x-prefixed hexadecimal; other address spaces use <percent-encoded-space>:0x<hex>.; This session uses Ghidra 12.2. The bridge is verified against 12.1.4; other 12.x (>=12.1) builds are accepted and the observed version is reported.; Pseudocode is Ghidra decompiler output, not original source and not text-equivalent to Hopper output.; External functions and functions without an analyzable body return null; other decompiler failures remain explicit.
// pseudocode: provider-specific; not original source


ulonglong FUN_0000ac1c(longlong param_1)

{
  char *pcVar1;
  byte bVar2;
  byte bVar3;
  undefined8 uVar4;
  ulonglong uVar5;
  byte bVar6;
  undefined1 uVar7;
  int iVar8;
  longlong lVar9;
  char cVar10;
  ushort uVar11;
  undefined1 local_res8 [8];
  undefined1 local_res10;
  ushort local_res11;
  undefined1 local_res13;
  
  FUN_0000a884('\f',param_1);
  FUN_000095bc(0x10,param_1);
  FUN_00009730('\0',param_1);
  FUN_00009730('\x01',param_1);
  bVar6 = 0;
  if (*(char *)(param_1 + 0x341) != '\0') {
    do {
      uVar5 = (ulonglong)bVar6;
      bVar6 = bVar6 + 1;
      *(undefined1 *)(uVar5 + 0x3b0 + param_1) = 0;
    } while (bVar6 < *(byte *)(param_1 + 0x341));
  }
  *(undefined1 *)(param_1 + 0x3ac) = 0;
  *(undefined1 *)(param_1 + 0x3ad) = 0;
  *(undefined1 *)(param_1 + 0x3ae) = 0;
  FUN_000095bc(8,param_1);
  uVar4 = FUN_0000b4e8(1,param_1);
  if ((char)uVar4 == '\0') {
    uVar7 = *(undefined1 *)(param_1 + 0x10);
    cVar10 = *(char *)(param_1 + 0x11);
    bVar6 = *(byte *)(param_1 + 0x341) | 0x80;
    local_res8[0] = 0;
    local_res13 = 0;
    *(byte *)(param_1 + 0x3b5) = bVar6;
    local_res10 = (undefined1)((ulonglong)*(uint *)(param_1 + 0x354) / 0xa8c);
    *(undefined1 *)(param_1 + 0x3b4) = local_res10;
    if (*(short *)(param_1 + 0x364) == 0) {
      *(undefined1 *)(param_1 + 0x3bc) = 0;
    }
    else {
      *(undefined1 *)(param_1 + 0x3bc) = 0x10;
    }
    local_res11 = (ushort)bVar6;
    FUN_0000bbe8(uVar7,cVar10,0x61800100,(longlong)&local_res10,0,local_res8,10);
    local_res10 = *(undefined1 *)(param_1 + 0x3bc);
    FUN_0000bbe8(uVar7,cVar10,0x50800107,(longlong)&local_res10,0,local_res8,10);
    uVar11 = *(ushort *)(param_1 + 0xc) & 0xff;
    if ((uVar11 == 0x14) || (uVar11 == 0xe)) {
      if (*(char *)(param_1 + 0x348) != '\0') {
        local_res10 = 1;
        FUN_0000bbe8(uVar7,cVar10,0x5080010a,(longlong)&local_res10,0,local_res8,10);
      }
      if ((*(char *)(param_1 + 0x129) == '\0') && (0x13 < *(byte *)(param_1 + 0x128))) {
        local_res10 = *(undefined1 *)(param_1 + 0x2b9);
        *(undefined1 *)(param_1 + 0x3cc) = local_res10;
        FUN_0000bbe8(uVar7,cVar10,0x50800115,(longlong)&local_res10,0,local_res8,10);
      }
    }
    FUN_000095bc(9,param_1);
    *(undefined1 *)(param_1 + 0x3b8) = 0;
    *(undefined1 *)(param_1 + 0x3b9) = 0;
    *(undefined1 *)(param_1 + 0x3ba) = 0;
    *(undefined1 *)(param_1 + 0x3bb) = 0;
    *(undefined1 *)(param_1 + 0x3ac) = 1;
    FUN_0000b1c4(param_1);
    FUN_00008174(400);
    FUN_0000b52c(1,param_1);
    *(undefined1 *)(param_1 + 0x3ac) = 2;
    do {
      local_res8[0] = 0;
      FUN_0000bbe8(*(undefined1 *)(param_1 + 0x10),*(char *)(param_1 + 0x11),0x83800103,
                   param_1 + 0x3b8,0,local_res8,10);
      if (*(byte *)(param_1 + 0x132) == 0) {
        iVar8 = 100;
        if (*(char *)(param_1 + 0x3ac) != '\x02') {
          iVar8 = 400;
        }
      }
      else {
        iVar8 = (uint)(*(byte *)(param_1 + 0x132) & 7) * 4000;
      }
      FUN_00008174(iVar8);
      FUN_0000b260(param_1);
      *(undefined1 *)(param_1 + 0x3ac) = 3;
      uVar5 = 0;
      if (*(char *)(param_1 + 0x341) != '\0') {
        do {
          bVar6 = (byte)uVar5;
          if (bVar6 == 0) {
            bVar2 = *(byte *)(param_1 + 0x3c0);
LAB_0000af11:
            bVar2 = bVar2 & 0xf;
          }
          else {
            if (bVar6 == 1) {
              bVar2 = *(byte *)(param_1 + 0x3c0);
            }
            else {
              bVar2 = *(byte *)(param_1 + 0x3c1);
              if (bVar6 == 2) goto LAB_0000af11;
            }
            bVar2 = bVar2 >> 4;
          }
          if ((bVar2 & 1) == 0) {
            *(undefined1 *)(param_1 + 0x3ac) = 2;
            bVar2 = *(byte *)(uVar5 + 0x3b8 + param_1);
            if ((bVar2 & 4) != 0) {
              *(undefined1 *)(param_1 + 0x3ad) = 1;
              goto LAB_0000b017;
            }
            if (bVar6 == 0) {
              bVar3 = *(byte *)(param_1 + 0x3c4);
LAB_0000af5b:
              bVar3 = bVar3 & 0xf;
            }
            else {
              if (bVar6 == 1) {
                bVar3 = *(byte *)(param_1 + 0x3c4);
              }
              else {
                bVar3 = *(byte *)(param_1 + 0x3c5);
                if (bVar6 == 2) goto LAB_0000af5b;
              }
              bVar3 = bVar3 >> 4;
            }
            if ((((bVar3 ^ bVar2) & 3) == 0) &&
               (pcVar1 = (char *)(uVar5 + 0x3b0 + param_1), *pcVar1 = *pcVar1 + '\x01',
               6 < *(byte *)(uVar5 + 0x3b0 + param_1))) {
              *(undefined1 *)(param_1 + 0x3ad) = 2;
              goto LAB_0000b017;
            }
            FUN_0000b20c(bVar6,param_1);
          }
          uVar5 = (ulonglong)(byte)(bVar6 + 1);
        } while ((byte)(bVar6 + 1) < *(byte *)(param_1 + 0x341));
        if (*(char *)(param_1 + 0x3ac) != '\x02') break;
        FUN_0000b1c4(param_1);
      }
    } while (*(char *)(param_1 + 0x3ac) == '\x02');
    bVar6 = 0;
    if (*(char *)(param_1 + 0x341) != '\0') {
      do {
        uVar5 = (ulonglong)bVar6;
        bVar6 = bVar6 + 1;
        *(undefined1 *)(uVar5 + 0x3b0 + param_1) = 0;
      } while (bVar6 < *(byte *)(param_1 + 0x341));
    }
    if ((*(byte *)(param_1 + 0x12a) & 0x40) == 0) {
      FUN_000095bc(10,param_1);
      uVar7 = 2;
    }
    else {
      FUN_000095bc(0x13,param_1);
      uVar7 = 3;
    }
    FUN_0000b52c(uVar7,param_1);
    *(undefined1 *)(param_1 + 0x3ac) = 4;
LAB_0000b03d:
    local_res8[0] = 0;
    FUN_0000bbe8(*(undefined1 *)(param_1 + 0x10),*(char *)(param_1 + 0x11),0x83800103,
                 param_1 + 0x3b8,0,local_res8,10);
    if (*(byte *)(param_1 + 0x132) == 0) {
      iVar8 = 100;
      if (*(char *)(param_1 + 0x3ac) != '\x02') {
        iVar8 = 400;
      }
    }
    else {
      iVar8 = (uint)(*(byte *)(param_1 + 0x132) & 7) * 4000;
    }
    FUN_00008174(iVar8);
    FUN_0000b260(param_1);
    *(undefined1 *)(param_1 + 0x3ac) = 5;
    bVar6 = 0;
    if (*(char *)(param_1 + 0x341) == '\0') goto LAB_0000b165;
LAB_0000b0c9:
    if (bVar6 == 0) {
      bVar2 = *(byte *)(param_1 + 0x3c0);
LAB_0000b0d4:
      bVar2 = bVar2 & 0xf;
    }
    else {
      if (bVar6 == 1) {
        bVar2 = *(byte *)(param_1 + 0x3c0);
      }
      else {
        bVar2 = *(byte *)(param_1 + 0x3c1);
        if (bVar6 == 2) goto LAB_0000b0d4;
      }
      bVar2 = bVar2 >> 4;
    }
    if ((bVar2 & 1) != 0) {
      if ((bVar2 != 7) || ((*(byte *)(param_1 + 0x3c2) & 1) == 0)) {
        *(undefined1 *)(param_1 + 0x3ac) = 4;
        uVar5 = (ulonglong)bVar6;
        cVar10 = *(char *)(uVar5 + 0x3b8 + param_1);
        lVar9 = param_1;
        FUN_0000b20c(bVar6,param_1);
        if ((cVar10 == *(char *)(uVar5 + 0x3b8 + param_1)) &&
           (pcVar1 = (char *)(uVar5 + 0x3b0 + param_1), *pcVar1 = *pcVar1 + '\x01',
           6 < *(byte *)(uVar5 + 0x3b0 + param_1))) {
          *(undefined1 *)(param_1 + 0x3ad) = 2;
          param_1 = lVar9;
          goto LAB_0000b017;
        }
      }
      bVar6 = bVar6 + 1;
      if (*(byte *)(param_1 + 0x341) <= bVar6) goto code_r0x0000b154;
      goto LAB_0000b0c9;
    }
    *(undefined1 *)(param_1 + 0x3ac) = 4;
    *(undefined1 *)(param_1 + 0x3ad) = 3;
LAB_0000b017:
    uVar4 = FUN_0000b52c(0,param_1);
    goto LAB_0000acb5;
  }
  *(undefined1 *)(param_1 + 0x3ad) = 4;
LAB_0000acb5:
  uVar5 = CONCAT71((int7)((ulonglong)uVar4 >> 8),8);
LAB_0000b18f:
  return uVar5;
code_r0x0000b154:
  if (*(char *)(param_1 + 0x3ac) != '\x04') goto LAB_0000b172;
  FUN_0000b1c4(param_1);
LAB_0000b165:
  if (*(char *)(param_1 + 0x3ac) != '\x04') goto LAB_0000b172;
  goto LAB_0000b03d;
LAB_0000b172:
  FUN_0000b52c(0,param_1);
  uVar5 = FUN_000095bc(0xb,param_1);
  *(undefined1 *)(param_1 + 0x3ae) = 1;
  uVar5 = uVar5 & 0xffffffffffffff00;
  goto LAB_0000b18f;
}

