// rea decompile_all
// name: FUN_00003fe4
// address: 0x3fe4
// body: available
// range: 0x3fe4-0x412d inclusive
// non_contiguous: false
// provider: Ghidra 12.2 (ghidra)
// analysis_profile: b722ba9b533187cab24b8570d037a38800b27dcb998dd0477927ae67009e267f
// limitations: The session serves operations only after Ghidra reports default auto-analysis complete; incomplete analysis does not expose partial results.; Ghidra Program checkpoint mode is disabled: closing discards metadata edits; original executable bytes are unchanged. For stock ELF/PE/Mach-O on Linux/macOS, set REA_GHIDRA_CHECKPOINT_DIR to a private absolute directory before starting REA (restart MCP after changing its startup environment).; Cancelling an active Ghidra request terminates its ephemeral database and discards session annotations. The selected target remains open; the next provider query imports the original artifact again.; Default-space addresses use lowercase 0x-prefixed hexadecimal; other address spaces use <percent-encoded-space>:0x<hex>.; This session uses Ghidra 12.2. The bridge is verified against 12.1.4; other 12.x (>=12.1) builds are accepted and the observed version is reported.; Pseudocode is Ghidra decompiler output, not original source and not text-equivalent to Hopper output.; External functions and functions without an analyzable body return null; other decompiler failures remain explicit.
// pseudocode: provider-specific; not original source


void FUN_00003fe4(longlong param_1)

{
  char cVar1;
  undefined4 uVar2;
  undefined1 uVar3;
  ushort uVar4;
  ushort uVar5;
  
  cVar1 = *(char *)(param_1 + 0x340);
  *(undefined1 *)(param_1 + 0x343) = *(undefined1 *)(param_1 + 0x11);
  *(undefined1 *)(param_1 + 0x342) = *(undefined1 *)(param_1 + 0x2b5);
  if (cVar1 == '\0') {
    *(undefined1 *)(param_1 + 0x341) = *(undefined1 *)(param_1 + 0x2ba);
    uVar2 = *(undefined4 *)(param_1 + 0x254 + (ulonglong)*(byte *)(param_1 + 0x2b9) * 4);
    *(undefined4 *)(param_1 + 0x354) = uVar2;
    *(undefined4 *)(param_1 + 0x350) = uVar2;
  }
  else {
    uVar4 = *(ushort *)(param_1 + 0x300);
    *(uint *)(param_1 + 0x350) = (uint)uVar4;
    *(uint *)(param_1 + 0x354) = (uint)uVar4;
    if (*(short *)(param_1 + 0x16) == 0) {
      if (cVar1 == '\x02') {
        uVar3 = 4;
        if ((0x4073 < uVar4) &&
           ((uVar5 = *(ushort *)(param_1 + 0xc) & 0xff, uVar5 == 2 || (uVar5 == 4)))) {
          *(undefined1 *)(param_1 + 0x341) = 8;
          *(uint *)(param_1 + 0x354) = (uint)(uVar4 >> 1);
          goto LAB_000040c7;
        }
      }
      else if (cVar1 == '\x03') {
        uVar3 = 4;
      }
      else {
        uVar4 = *(ushort *)(param_1 + 0xc) & 0xff;
        if ((uVar4 == 2) || (uVar3 = 4, uVar4 == 4)) {
          uVar3 = 7;
        }
      }
      *(undefined1 *)(param_1 + 0x341) = uVar3;
    }
    else {
      *(undefined1 *)(param_1 + 0x341) = 0xc;
    }
  }
LAB_000040c7:
  if (*(ushort *)(param_1 + 0x16) == 0) {
    if ((*(char *)(param_1 + 0xc) == '\x14') && (uVar3 = 1, (*(byte *)(param_1 + 0x131) & 1) != 0))
    goto LAB_00004102;
  }
  else {
    uVar3 = 1;
    if ((*(byte *)(param_1 + 0x131) & 1) != 0) goto LAB_00004102;
    uVar4 = *(ushort *)(param_1 + 0x16) & 0xff;
    if ((uVar4 == 0x23) || (uVar4 == 0x22)) {
      uVar3 = 0x11;
      goto LAB_00004102;
    }
  }
  uVar3 = 0;
LAB_00004102:
  *(undefined1 *)(param_1 + 0x348) = uVar3;
  *(undefined4 *)(param_1 + 0x358) = 2;
  *(undefined1 *)(param_1 + 0x369) = 0;
  *(undefined2 *)(param_1 + 0x366) = 0;
  *(undefined2 *)(param_1 + 0x364) = 0;
  *(undefined1 *)(param_1 + 0x368) = 0;
  return;
}

