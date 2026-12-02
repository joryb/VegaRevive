// rea decompile_all
// name: FUN_00005474
// address: 0x5474
// body: available
// range: 0x5474-0x56de inclusive
// non_contiguous: false
// provider: Ghidra 12.2 (ghidra)
// analysis_profile: b722ba9b533187cab24b8570d037a38800b27dcb998dd0477927ae67009e267f
// limitations: The session serves operations only after Ghidra reports default auto-analysis complete; incomplete analysis does not expose partial results.; Ghidra Program checkpoint mode is disabled: closing discards metadata edits; original executable bytes are unchanged. For stock ELF/PE/Mach-O on Linux/macOS, set REA_GHIDRA_CHECKPOINT_DIR to a private absolute directory before starting REA (restart MCP after changing its startup environment).; Cancelling an active Ghidra request terminates its ephemeral database and discards session annotations. The selected target remains open; the next provider query imports the original artifact again.; Default-space addresses use lowercase 0x-prefixed hexadecimal; other address spaces use <percent-encoded-space>:0x<hex>.; This session uses Ghidra 12.2. The bridge is verified against 12.1.4; other 12.x (>=12.1) builds are accepted and the observed version is reported.; Pseudocode is Ghidra decompiler output, not original source and not text-equivalent to Hopper output.; External functions and functions without an analyzable body return null; other decompiler failures remain explicit.
// pseudocode: provider-specific; not original source


ushort FUN_00005474(longlong param_1)

{
  bool bVar1;
  char cVar2;
  ulonglong uVar3;
  char *pcVar4;
  ushort uVar5;
  ushort uVar6;
  ushort uVar7;
  int iVar8;
  undefined2 local_38;
  undefined1 local_36;
  undefined1 auStack_35 [7];
  undefined4 local_2e;
  undefined2 local_2a;
  
  uVar6 = *(ushort *)(param_1 + 0x16);
  iVar8 = 0;
  uVar5 = *(ushort *)(param_1 + 0xc) & 0xff;
  if ((uVar5 != 5) && (*(char *)(param_1 + 0x11) != '\0')) {
    uVar3 = FUN_000080a8(CONCAT71((int7)((ulonglong)param_1 >> 8),2),*(char *)(param_1 + 0x11));
    iVar8 = (int)uVar3;
    *(char *)(param_1 + 0x14a) = (char)uVar3;
  }
  uVar7 = *(ushort *)(param_1 + 0x148);
  if ((((uVar7 & 4) != 0) && (bVar1 = FUN_000056e0((int *)(param_1 + 0x28)), bVar1)) &&
     (((uVar5 == 0x14 || (uVar5 == 0xe)) || (((uVar5 != 5 && (iVar8 == 2)) && ((uVar7 & 2) != 0)))))
     ) {
    return uVar7;
  }
  if (*(char *)(param_1 + 0x10) == '\0') {
    *(undefined2 *)(param_1 + 0x148) = 0;
    return 0;
  }
  FUN_0000e760((undefined4 *)(param_1 + 0x28),0,0x124);
  if (uVar6 == 0) {
    uVar6 = *(ushort *)(param_1 + 0xc) & 0xff;
    if (uVar6 != 0x14) {
      if (uVar6 == 0x13) {
        local_2e = 0;
        local_2a = 0;
        local_38 = 0;
        _local_36 = CONCAT71(1,*(undefined1 *)(param_1 + 0x10));
        FUN_00007dac((longlong)&local_38,0x4f);
        cVar2 = '\x02';
        if (auStack_35[1] == '\x13') goto LAB_000055a2;
      }
      cVar2 = '\x01';
      goto LAB_000055a2;
    }
  }
  else {
    uVar6 = uVar6 & 0xff;
    if ((uVar6 != 0x23) && (cVar2 = '\x01', uVar6 != 0x22)) goto LAB_000055a2;
  }
  cVar2 = '\x02';
LAB_000055a2:
  *(char *)(param_1 + 0x14b) = cVar2;
  if (cVar2 == '\0') {
    return 0;
  }
  if (cVar2 == '\x02') {
    uVar3 = FUN_0000b678(param_1);
    if ((char)uVar3 != '\0') {
      return 0;
    }
    *(undefined2 *)(param_1 + 0x148) = 8;
  }
  uVar3 = FUN_0000a8dc(param_1,(uint *)(param_1 + 0x28),*(char *)(param_1 + 0x14b),0);
  if ((((char)uVar3 == '\0') && (*(int *)(param_1 + 0x2c) == 0xffffff)) &&
     (*(int *)(param_1 + 0x28) == -0x100)) {
    bVar1 = FUN_000056e0((int *)(param_1 + 0x28));
    if (bVar1) {
      *(ushort *)(param_1 + 0x148) = *(ushort *)(param_1 + 0x148) | 6;
    }
    else {
      *(ushort *)(param_1 + 0x148) = *(ushort *)(param_1 + 0x148) | 2;
    }
    if ((uVar5 == 0x14) || (uVar5 == 0xe)) {
      FUN_00007d44(6);
    }
    else if (((*(char *)(param_1 + 0xa6) != '\0') &&
             (FUN_0000a8dc(param_1,(uint *)(param_1 + 0xa8),*(char *)(param_1 + 0x14b),0x80),
             *(char *)(param_1 + 0xa6) != '\0')) &&
            (pcVar4 = (char *)(param_1 + 0xad), *(char *)(param_1 + 0xa8) == 'p')) {
      for (; pcVar4 < (char *)((ulonglong)*(byte *)(param_1 + 0xaa) + 0xad + param_1);
          pcVar4 = pcVar4 + (byte)(pcVar4[2] + 3)) {
        if (*pcVar4 == '\x12') goto LAB_000056a7;
      }
      pcVar4 = (char *)0x0;
LAB_000056a7:
      if ((pcVar4 != (char *)0x0) && ((pcVar4[3] & 7U) == 0)) {
        *(undefined2 *)(param_1 + 0x148) = 0;
      }
    }
  }
  return *(ushort *)(param_1 + 0x148);
}

