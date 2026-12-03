# VegaRevive Universal

Universal is a fourth logical firmware research lane. Stock, Pro and
Hybrid retain their existing foundations. Universal keeps the MI25 PCI
identity and board initialization as the compatibility baseline.

UNIVERSAL-NATIVE investigates signed native driver matching.
UNIVERSAL-COMPUTE targets headless compute.
UNIVERSAL-DISPLAY adds physical graphics qualification.
UNIVERSAL-MULTI adds independent secondary cards and concurrent workloads.

```sh
python3 -m firmware.branches list
python3 -m firmware.research profile MI25_ROM UNIVERSAL-NATIVE --board D05133
python3 -m firmware.universal MI25_ROM WX_ROM --mode UNIVERSAL-DISPLAY
```

The selective planner records the exact original display-device mask
bytes and the donor mask bytes at their revision-specific offsets. It
rejects this isolated replacement because connector paths, encoder,
AUX/HPD and physical routing remain unvalidated. No proven minimum firmware
modification exists yet. The planner emits a dependency-aware proposal,
not a ROM image. New memory timings, voltages and protection edits have
no enabled path.

The earlier REA analysis showed that the GOP's internal family table
accepts both investigated PCI IDs, while its ordinary ROM path rejects
the MI25's zero display mask. That evidence establishes a GOP dependency.
It does not establish the Windows driver's initialization requirements.
[Mask proposal review](../benchmarks/phase5b/universal-mask-review.json) · [Existing GOP evidence](FIRMWARE_ANALYSIS.md)
