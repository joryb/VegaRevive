// rea decompile_all
// name: FUN_000028a8
// address: 0x28a8
// body: available
// range: 0x28a8-0x2e22 inclusive
// non_contiguous: false
// provider: Ghidra 12.2 (ghidra)
// analysis_profile: b722ba9b533187cab24b8570d037a38800b27dcb998dd0477927ae67009e267f
// limitations: The session serves operations only after Ghidra reports default auto-analysis complete; incomplete analysis does not expose partial results.; Ghidra Program checkpoint mode is disabled: closing discards metadata edits; original executable bytes are unchanged. For stock ELF/PE/Mach-O on Linux/macOS, set REA_GHIDRA_CHECKPOINT_DIR to a private absolute directory before starting REA (restart MCP after changing its startup environment).; Cancelling an active Ghidra request terminates its ephemeral database and discards session annotations. The selected target remains open; the next provider query imports the original artifact again.; Default-space addresses use lowercase 0x-prefixed hexadecimal; other address spaces use <percent-encoded-space>:0x<hex>.; This session uses Ghidra 12.2. The bridge is verified against 12.1.4; other 12.x (>=12.1) builds are accepted and the observed version is reported.; Pseudocode is Ghidra decompiler output, not original source and not text-equivalent to Hopper output.; External functions and functions without an analyzable body return null; other decompiler failures remain explicit.
// pseudocode: provider-specific; not original source


/* WARNING: Removing unreachable block (ram,0x00002914) */

longlong FUN_000028a8(longlong param_1,longlong param_2)

{
  undefined2 uVar1;
  undefined2 uVar2;
  longlong lVar3;
  char cVar4;
  ushort uVar5;
  longlong lVar6;
  ulonglong uVar7;
  undefined8 uVar8;
  wchar_t *pwVar9;
  char *pcVar10;
  undefined8 *puVar11;
  undefined1 *puVar12;
  byte bVar13;
  wchar_t wVar14;
  undefined1 *puVar15;
  short *psVar16;
  wchar_t *pwVar17;
  wchar_t *pwVar18;
  undefined **ppuVar19;
  undefined4 local_res8 [2];
  int local_res10 [2];
  longlong local_res18;
  longlong local_res20;
  longlong local_48 [2];
  
  lVar6 = (**(code **)(DAT_0000e8c8 + 0x118))
                    (*(undefined8 *)(param_2 + 8),0xc58,param_2 + 0x20,
                     *(undefined8 *)(param_1 + 0x28),*(undefined8 *)(param_2 + 8),0x10);
  if (-1 < lVar6) {
    *(undefined8 *)(param_2 + 0x60) = *(undefined8 *)(*(longlong *)(param_2 + 0x20) + 0x98);
    lVar6 = (**(code **)(*(longlong *)(param_2 + 0x20) + 0x78))(*(longlong *)(param_2 + 0x20),0,0);
    if (-1 < lVar6) {
      *(undefined1 *)(param_2 + 0xe8) = 1;
      lVar6 = (**(code **)(*(longlong *)(param_2 + 0x20) + 0x78))(*(longlong *)(param_2 + 0x20),2);
      if (-1 < lVar6) {
        if (*(char *)(param_2 + 0x10c) == '\0') {
          lVar6 = *(longlong *)(param_2 + 0x20);
          if (lVar6 == 0) {
            DAT_0000e7e8 = param_2;
            return -0x7ffffffffffffffd;
          }
          DAT_0000e7e8 = param_2;
          (**(code **)(lVar6 + 0x80))(lVar6,0,0,&local_res20);
          lVar6 = *(longlong *)(local_res20 + 0x1e);
          lVar3 = *(longlong *)(local_res20 + 0xe);
          *(undefined1 *)(param_2 + 0xdc) = 3;
          *(undefined4 *)(param_2 + 0xf8) = 0;
          *(longlong *)(param_2 + 0xf0) = lVar6 + lVar3;
          *(longlong *)(param_2 + 0x50) = param_2;
          *(undefined8 *)(param_2 + 0x48) = *(undefined8 *)(param_2 + 0x60);
          local_res8[0] = 2;
          FUN_00007dac((longlong)local_res8,6);
          *(undefined4 *)(param_2 + 0x68) = local_res8[0];
          uVar7 = FUN_00008288();
          FUN_00007604(10,(uint)uVar7);
          uVar8 = FUN_00005048();
          *(char *)(param_2 + 0xca) = (char)uVar8;
          if ((char)uVar8 == '\0') {
            ppuVar19 = &PTR_DAT_00000ad8;
            do {
              for (pwVar18 = (wchar_t *)ppuVar19[1]; wVar14 = *pwVar18, wVar14 != L'\0';
                  pwVar18 = pwVar18 + 1) {
                pwVar17 = L"Release";
                pwVar9 = pwVar18;
                if (wVar14 == L'R') {
                  do {
                    if (wVar14 == L'\0') break;
                    pwVar9 = pwVar9 + 1;
                    pwVar17 = pwVar17 + 1;
                    wVar14 = *pwVar9;
                  } while (wVar14 == *pwVar17);
                  if (*pwVar17 == L'\0') goto LAB_00002a85;
                }
                if (*pwVar9 == L'\0') goto LAB_00002aaf;
              }
              pwVar18 = (wchar_t *)0x0;
LAB_00002a85:
              if (pwVar18 != (wchar_t *)0x0) {
                pwVar9 = L"INVALID";
                lVar6 = 0;
                do {
                  pwVar9 = pwVar9 + 1;
                  lVar6 = lVar6 + 1;
                } while (*pwVar9 != L'\0');
                FUN_0000d34c(pwVar18,L"INVALID",lVar6);
              }
LAB_00002aaf:
              ppuVar19 = ppuVar19 + 2;
            } while (*ppuVar19 != (undefined *)0x0);
          }
          lVar6 = FUN_00007d44(0x16);
          if (*(byte *)(lVar6 + 3) < 4) {
            uVar5 = 0;
          }
          else {
            uVar5 = *(ushort *)(lVar6 + 4);
          }
          *(uint *)(param_2 + 0x110) = (uint)uVar5;
          if (uVar5 != 0) {
            FUN_00002e24(param_2);
          }
          uVar8 = FUN_00003438(param_2,0,0);
          if (((char)uVar8 != '\0') && (*(int *)(param_2 + 0x8b8) != 0)) {
            if (*(int *)(param_2 + 0x8b8) < 0) {
              FUN_00003658((uint *)(param_2 + 0x8b8));
            }
            lVar6 = FUN_00007d44(0x11);
            bVar13 = 0;
            do {
              uVar7 = (ulonglong)bVar13;
              if (*(short *)(lVar6 + 4 + uVar7 * 2) == -1) goto LAB_00002b63;
              if (*(int *)(param_2 + 0x8b8 + uVar7 * 4) == 0) break;
              bVar13 = bVar13 + 1;
              *(undefined2 *)(lVar6 + 4 + uVar7 * 2) = *(undefined2 *)(param_2 + 0x8b8 + uVar7 * 4);
            } while (bVar13 < 6);
            *(undefined2 *)(lVar6 + 4 + (ulonglong)bVar13 * 2) = 0xffff;
          }
LAB_00002b63:
          if ((*(byte *)(param_2 + 0x110) & 2) != 0) {
            *(undefined4 *)(param_2 + 0x8b0) = 2;
            pcVar10 = FUN_00004298(2);
            puVar11 = (undefined8 *)FUN_000027fc(-(uint)(pcVar10 != (char *)0x0) & 0x48,param_2);
            FUN_00002860(param_2,2);
            *(undefined4 *)(param_2 + 0x114) = 0;
            if (puVar11[5] == 0) {
              lVar6 = 0x100;
              puVar12 = (undefined1 *)FUN_0000e2bc(4,0x100);
              if (puVar12 != (undefined1 *)0x0) {
                puVar15 = puVar12;
                do {
                  lVar6 = lVar6 + -1;
                  *puVar15 = 0;
                  puVar15 = puVar15 + 1;
                } while (lVar6 != 0);
              }
              puVar11[5] = puVar12;
            }
            FUN_000083cc(0,0);
            FUN_00005298(*(ushort *)((longlong)puVar11 + 0x74),(undefined1 *)puVar11[5],'\x01');
            FUN_000022ac(param_1,*(char **)(param_2 + 0x10),param_2);
            lVar6 = FUN_00003308((longlong)puVar11);
            if ((-1 < lVar6) &&
               (uVar8 = FUN_000053a8(*(ushort *)((longlong)puVar11 + 0x74),(int *)puVar11[0x12],
                                     *(ushort *)(puVar11 + 0x11)), (char)uVar8 == '\0')) {
              FUN_000032d0((longlong)puVar11);
            }
            uVar8 = FUN_00003438(param_2,1,*puVar11);
            if ((((char)uVar8 != '\0') && (*(int *)(param_2 + 0x8f8) != 0)) &&
               ((*(byte *)(param_2 + 0x110) & 2) != 0)) {
              uVar1 = *(undefined2 *)(param_2 + 0x918);
              uVar2 = *(undefined2 *)(param_2 + 0x916);
              FUN_000086e4(*(char *)(param_2 + 0x908),*(char *)(param_2 + 0x909),
                           *(char *)(param_2 + 0x90c),*(char *)(param_2 + 0x90d),
                           *(char *)(param_2 + 0x90e),*(char *)(param_2 + 0x90a),
                           *(char *)(param_2 + 0x90b));
              FUN_000080f8('\x06',uVar1,uVar2);
            }
          }
          uVar5 = FUN_00007330();
          lVar6 = DAT_0000e8c8;
          *(uint *)(param_2 + 0x110) = (uint)uVar5;
          lVar6 = (**(code **)(lVar6 + 0x140))(0xa20,0,&DAT_0000e898);
          if (lVar6 < 0) {
            DAT_0000e898 = 0;
          }
          lVar6 = (**(code **)(DAT_0000e8c8 + 0x140))(0xa30,0,&DAT_0000e8a0);
          if (lVar6 < 0) {
            DAT_0000e8a0 = 0;
          }
          cVar4 = FUN_0000631c(*(longlong *)(param_2 + 0x20),&local_res18,local_48);
          if (cVar4 == '\0') {
            if (local_res18 == 0) {
              FUN_0000647c(*(longlong *)(param_2 + 0x20));
            }
            else {
              FUN_00006644(*(longlong *)(param_2 + 0x20),local_48[0],&local_res18);
            }
          }
          pcVar10 = (char *)((ulonglong)*(ushort *)(*(longlong *)(param_2 + 0x60) + 0x6e) +
                            *(longlong *)(param_2 + 0x60));
          lVar6 = 0;
          cVar4 = *pcVar10;
          while (cVar4 != '\0') {
            lVar6 = lVar6 + 1;
            cVar4 = pcVar10[lVar6];
          }
          psVar16 = (short *)(param_2 + 0x94c);
          for (pcVar10 = pcVar10 + lVar6 + 1; *pcVar10 != '\0'; pcVar10 = pcVar10 + 1) {
            *psVar16 = (short)*pcVar10;
            psVar16 = psVar16 + 1;
          }
          *psVar16 = 0;
          *(undefined1 *)(param_2 + 0x10c) = 1;
          local_res10[0] = 1;
          FUN_00007dac((longlong)local_res10,6);
          *(ulonglong *)(param_2 + 0x100) = (ulonglong)(local_res10[0] - 1) << 0x14;
          DAT_0000e7f8 = *(undefined8 *)(param_2 + 8);
        }
        lVar6 = 0;
      }
    }
  }
  return lVar6;
}

