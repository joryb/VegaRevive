// rea decompile_all
// name: FUN_00005ddc
// address: 0x5ddc
// body: available
// range: 0x5ddc-0x5fff inclusive
// non_contiguous: false
// provider: Ghidra 12.2 (ghidra)
// analysis_profile: b722ba9b533187cab24b8570d037a38800b27dcb998dd0477927ae67009e267f
// limitations: The session serves operations only after Ghidra reports default auto-analysis complete; incomplete analysis does not expose partial results.; Ghidra Program checkpoint mode is disabled: closing discards metadata edits; original executable bytes are unchanged. For stock ELF/PE/Mach-O on Linux/macOS, set REA_GHIDRA_CHECKPOINT_DIR to a private absolute directory before starting REA (restart MCP after changing its startup environment).; Cancelling an active Ghidra request terminates its ephemeral database and discards session annotations. The selected target remains open; the next provider query imports the original artifact again.; Default-space addresses use lowercase 0x-prefixed hexadecimal; other address spaces use <percent-encoded-space>:0x<hex>.; This session uses Ghidra 12.2. The bridge is verified against 12.1.4; other 12.x (>=12.1) builds are accepted and the observed version is reported.; Pseudocode is Ghidra decompiler output, not original source and not text-equivalent to Hopper output.; External functions and functions without an analyzable body return null; other decompiler failures remain explicit.
// pseudocode: provider-specific; not original source


void FUN_00005ddc(ushort *param_1,ushort *param_2)

{
  ushort uVar1;
  ushort uVar2;
  ushort uVar3;
  ushort uVar4;
  ushort uVar5;
  ushort uVar6;
  byte bVar7;
  
  bVar7 = *(byte *)((longlong)param_1 + 0x11);
  uVar1 = *param_1;
  *param_2 = uVar1;
  bVar7 = bVar7 >> 3 & 3;
  uVar5 = (ushort)((byte)param_1[2] & 0xf0) * 0x10 + (ushort)(byte)param_1[1];
  param_2[1] = uVar5;
  uVar3 = *(ushort *)((longlong)param_1 + 3) & 0xfff;
  param_2[2] = uVar3;
  uVar4 = (ushort)(*(byte *)((longlong)param_1 + 7) & 0xf0) * 0x10 +
          (ushort)*(byte *)((longlong)param_1 + 5);
  param_2[3] = uVar4;
  uVar6 = param_1[3] & 0xfff;
  param_2[4] = uVar6;
  param_2[5] = (ushort)(*(byte *)((longlong)param_1 + 0xb) & 0xc0) * 4 + (ushort)(byte)param_1[4];
  param_2[6] = (ushort)(*(byte *)((longlong)param_1 + 0xb) & 0x30) * 0x10 +
               (ushort)*(byte *)((longlong)param_1 + 9);
  param_2[7] = (ushort)(*(byte *)((longlong)param_1 + 0xb) & 0xc) * 4 +
               (ushort)(byte)((byte)param_1[5] >> 4);
  param_2[8] = (ushort)(*(byte *)((longlong)param_1 + 0xb) & 3) * 0x10 +
               (ushort)((byte)param_1[5] & 0xf);
  param_2[9] = (ushort)((byte)param_1[7] & 0xf0) * 0x10 + (ushort)(byte)param_1[6];
  param_2[10] = *(ushort *)((longlong)param_1 + 0xd) & 0xfff;
  *(undefined1 *)(param_2 + 0xb) = *(undefined1 *)((longlong)param_1 + 0xf);
  uVar2 = param_1[8];
  *(undefined1 *)(param_2 + 0xd) = 0;
  *(char *)((longlong)param_2 + 0x17) = (char)uVar2;
  if ((uVar3 == 0) || (uVar6 == 0)) {
    *(undefined1 *)((longlong)param_2 + 0x1b) = 0x3c;
  }
  else {
    *(char *)((longlong)param_2 + 0x1b) =
         (char)(((ulonglong)((uint)uVar1 * 10000) / (ulonglong)((uint)uVar5 + (uint)uVar3)) /
               (ulonglong)((uint)uVar6 + (uint)uVar4));
  }
  param_2[0xc] = 0;
  if ((*(byte *)((longlong)param_1 + 0x11) & 0x80) != 0) {
    param_2[0xc] = 0x80;
    if (bVar7 == 2) {
      param_2[0xc] = 0xc0;
    }
    param_2[3] = param_2[3] * 2;
    param_2[4] = param_2[4] * 2;
    param_2[7] = param_2[7] * 2;
    param_2[8] = param_2[8] * 2;
  }
  if (bVar7 == 3) {
    if ((*(byte *)((longlong)param_1 + 0x11) & 2) == 0) {
      param_2[0xc] = param_2[0xc] | 2;
    }
    if ((*(byte *)((longlong)param_1 + 0x11) & 4) == 0) {
      param_2[0xc] = param_2[0xc] | 4;
    }
  }
  return;
}

