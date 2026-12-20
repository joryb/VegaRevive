# MI25 and WX 9100 firmware comparison

[2026-12-20 workstation checkpoint · MiniDP, GPU cooling and recovery](kernel/wathai/README.md)

**64-CU trial result.** Both cards enumerated 64 CUs. Brown returned
262,144 correct lane results across all 64 CUs at its stock 110 W limit.
This is a boot-specific trial. Sustained stability remains unverified.

[Driver source and recovery](kernel/README.md) · [64-CU results](coverage64.txt) · [Telemetry](evidence/README.md)

See the [findings log](FINDINGS.md) for power delivery, cooling, and open hardware checks.

The stock read-only DRM device queries in [03.txt](03.txt) and [06.txt](06.txt) show 14 and 16 active CUs per shader engine respectively. KFD agrees (224 and 256 SIMDs at four SIMDs per CU). The amdgpu disable_cu parameter was unset.

Separate [per-engine register observations](masks.json) show that all eight
inactive CUs on brown are accounted for by its user mask. Both boards read
zero in the CC inactive field. No disabled CU was activated or tested.
See the [readback method and interpretation](FINDINGS.md#separate-cu-mask-fields-on-stock-cards).

| Image | VBIOS | PowerTune socket | Display paths | Fan flags | Additional CU routine |
|---|---|---:|---:|---|---|
| Brown MI25 | 113-D0513500-S00 | 110 W | 0 | 0x80 | Present |
| Green MI25 | 113-D0513300-C104 | 260 W | 0 | 0x80 | Absent |
| AMD WX 9100 | 113-D0510100-110 | 170 W | 9 | 0x02 | Absent |
| HP WX 9100 | 113-D0510300-100 | 170 W | 9 | 0x02 | Absent |

Both MI25 inputs are driver-exposed VBIOS images. The WX file named padded contains a separate HP firmware build with zeros after the first 256 KiB. The two WX images have distinct PCI subsystem IDs. All four list the same HBM part string. The HP image and green card share byte-identical ASIC_Init, UMC_Info and VRAM_Info tables. VoltageObjectInfo differs. Display paths describe firmware routing only.

## Static evidence

ASIC_Init includes a call to command 0x3d at relative offset 0x60. The brown image has an additional call to table 0x20 with parameter 0x100e0000. Its routine selects four shader engines, counts available units in a 16-bit mask and applies a ceiling of 14 on each. The three other images share the same 81-byte table 0x3d and lack table 0x20. The separate community MI25 sample contains the same 0x3d and 0x20 as the brown board.

compare.py interprets only the observed command subset with synthetic register storage. It models entering the routine, without proving which branches ran at boot. With no initially inactive units it predicts user mask 0xc000 for each engine, matching the observed active mask 0x3fff. With an initial inactive mask of 0xc000 it makes no additional change. The Linux driver combines the two masks before reporting them. The underlying physical CU count and stability of the inactive units remain unknown. No card was reflashed or tuned.

## Reproduction

From the repository root, supply local copies of the four images in the order
shown in the table. The tool checks the SHA-256 values in [summary.json](summary.json)
before simulating the command. It creates a new directory with a summary and
four pairwise comparisons. Keep the original filenames for byte-for-byte
reproduction of the summary.

```sh
PYTHONPATH=. python3 firmware/analysis/mi25-cu/compare.py \
  "$BROWN_ROM" "$GREEN_ROM" "$AMD_WX_ROM" "$HP_WX_ROM" \
  --output "$HOME/mi25-comparison"
```

On Linux with libdrm development headers, query each MI25 using its current
render node. Verify PCI addresses locally before reusing the examples.

```sh
cc -Wall -O2 $(pkg-config --cflags libdrm) firmware/analysis/mi25-cu/cu.c -o /tmp/mi25-cu
/tmp/mi25-cu /dev/dri/by-path/pci-0000:03:00.0-render
/tmp/mi25-cu /dev/dri/by-path/pci-0000:06:00.0-render
```

See Linux v6.8's [ATOM interpreter](https://github.com/torvalds/linux/blob/v6.8/drivers/gpu/drm/amd/amdgpu/atom.c),
[active mask calculation](https://github.com/torvalds/linux/blob/v6.8/drivers/gpu/drm/amd/amdgpu/gfx_v9_0.c#L7188-L7201)
and [DRM query](https://github.com/torvalds/linux/blob/v6.8/drivers/gpu/drm/amd/amdgpu/amdgpu_kms.c#L915-L921).
