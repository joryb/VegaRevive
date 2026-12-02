// rea decompile_all
// name: FUN_00002050
// address: 0x2050
// body: available
// range: 0x2050-0x22ab inclusive
// non_contiguous: false
// provider: Ghidra 12.2 (ghidra)
// analysis_profile: b722ba9b533187cab24b8570d037a38800b27dcb998dd0477927ae67009e267f
// limitations: The session serves operations only after Ghidra reports default auto-analysis complete; incomplete analysis does not expose partial results.; Ghidra Program checkpoint mode is disabled: closing discards metadata edits; original executable bytes are unchanged. For stock ELF/PE/Mach-O on Linux/macOS, set REA_GHIDRA_CHECKPOINT_DIR to a private absolute directory before starting REA (restart MCP after changing its startup environment).; Cancelling an active Ghidra request terminates its ephemeral database and discards session annotations. The selected target remains open; the next provider query imports the original artifact again.; Default-space addresses use lowercase 0x-prefixed hexadecimal; other address spaces use <percent-encoded-space>:0x<hex>.; This session uses Ghidra 12.2. The bridge is verified against 12.1.4; other 12.x (>=12.1) builds are accepted and the observed version is reported.; Pseudocode is Ghidra decompiler output, not original source and not text-equivalent to Hopper output.; External functions and functions without an analyzable body return null; other decompiler failures remain explicit.
// pseudocode: provider-specific; not original source


void FUN_00002050(longlong param_1,longlong param_2)

{
  longlong lVar1;
  undefined1 *puVar2;
  undefined8 *puVar3;
  byte bVar4;
  
  lVar1 = DAT_0000e8c8;
  if ((*(longlong *)(param_2 + 0x130) != 0) &&
     (*(int *)(param_2 + 0x184) != *(int *)(param_2 + 0x114))) {
    *(undefined4 *)(param_2 + 0x184) = 0;
    (**(code **)(lVar1 + 0x120))
              (*(undefined8 *)(param_2 + 8),0xc58,*(undefined8 *)(param_1 + 0x28),
               *(undefined8 *)(param_2 + 0x120));
    (**(code **)(DAT_0000e8c8 + 0x150))
              (*(undefined8 *)(param_2 + 0x120),0xc48,*(undefined8 *)(param_2 + 0x130),0xc18,
               param_2 + 0x28,0);
    *(undefined8 *)(param_2 + 0x130) = 0;
    *(undefined8 *)(param_2 + 0x120) = 0;
    lVar1 = 0x44;
    puVar2 = (undefined1 *)(param_2 + 0x140);
    do {
      lVar1 = lVar1 + -1;
      *puVar2 = 0;
      puVar2 = puVar2 + 1;
    } while (lVar1 != 0);
    if (*(longlong *)(param_2 + 0x128) != 0) {
      (**(code **)(DAT_0000e8c8 + 0x48))();
      *(undefined8 *)(param_2 + 0x128) = 0;
    }
  }
  puVar3 = (undefined8 *)(param_2 + 0x188);
  bVar4 = 0;
  if (*(char *)(param_2 + 0x10e) != '\0') {
    do {
      if (*(char *)((longlong)puVar3 + 0x71) == '\0') {
        if (puVar3[2] != 0) {
          (**(code **)(DAT_0000e8c8 + 0x120))
                    (*(undefined8 *)(param_2 + 8),0xc58,*(undefined8 *)(param_1 + 0x28),*puVar3);
          puVar3[3] = 0;
          if ((puVar3[9] != 0) &&
             (lVar1 = (**(code **)(DAT_0000e8c8 + 0x150))(*puVar3,0xc18,param_2 + 0x28,0),
             -1 < lVar1)) {
            puVar3[9] = 0;
          }
          if (*(char *)((longlong)puVar3 + 0x7c) != '\0') {
            FUN_000026dc(puVar3);
          }
          lVar1 = (**(code **)(DAT_0000e8c8 + 0x150))(*puVar3,0xc48,puVar3[2],0xc28,puVar3 + 4,0);
          if (-1 < lVar1) {
            if (puVar3[5] != 0) {
              (**(code **)(DAT_0000e8c8 + 0x48))();
            }
            puVar3[2] = 0;
            *puVar3 = 0;
            puVar3[5] = 0;
            *(undefined4 *)(puVar3 + 4) = 0;
          }
        }
      }
      else if (puVar3[2] != 0) {
        if (((puVar3[9] != 0) &&
            (*(uint *)(param_2 + 0x114) != (uint)*(ushort *)((longlong)puVar3 + 0x74))) &&
           (lVar1 = (**(code **)(DAT_0000e8c8 + 0x150))(*puVar3,0xc18,param_2 + 0x28,0), -1 < lVar1)
           ) {
          puVar3[9] = 0;
        }
        if ((*(char *)((longlong)puVar3 + 0x7c) != '\0') &&
           ((*(uint *)(param_2 + 0x114) & (uint)*(ushort *)((longlong)puVar3 + 0x74)) == 0)) {
          FUN_000026dc(puVar3);
        }
      }
      bVar4 = bVar4 + 1;
      puVar3 = puVar3 + 0x13;
    } while (bVar4 < *(byte *)(param_2 + 0x10e));
  }
  return;
}

