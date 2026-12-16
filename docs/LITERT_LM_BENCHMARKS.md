# Short inference checks

[Measured JSON](../benchmarks/litert/gfx902.json) records Qwen3 dynamic INT4,
256 context, top-k 1, seed 7, thinking disabled and a 12-token cap.
The GPU engine initialized once in 2.37 s. Both prompts used 25 prefill tokens.

| Input | Reply | Prefill tokens/s | Decode tokens/s | TTFT s | Process engine delta ms |
|---|---|---:|---:|---:|---:|
| 2+2 | 2 + 2 = 4. | 90.04 | 40.44 | 0.302 | 489.89 |
| 3+5 | 3 + 5 = 8. | 108.96 | 48.28 | 0.250 | 435.19 |

Each reply used nine reported decode tokens. Neither followed the exact number-only
instruction. CPU answered 2. for the first question, including on repeated API
calls. CPU used three decode tokens, so ratios would mislead. These measurements
cannot establish coding quality, parity, sustained throughput or MI25 performance.

Use run --repeat 2 for fresh conversations on one loaded engine. Set --context
only within the model's native limit. Raising the KV ceiling does not exercise
context retention. No long-context, power, energy, PCIe, SSD throughput,
peak per-process VRAM, tool reliability or matched GGUF comparisons were verified.
Do not use system-wide busy readings alone as attribution.

The bounded GFX902 harness called generate() with a preloaded engine and
DRI_PRIME=pci-0000_09_00_0! on RADV. It did not run the MI25 supervisor.
The final change tightened the pre-dispatch check to one address and
restricted deltas to gfx and compute engines. The original trace showed
drm-engine-gfx on that address. The tightened path awaits hardware replay.

Offline regression on this checkout ran 463 tests, 446 passed and 17 skipped.
Three archive tests initially blocked on disk reserves. The full run passed
with TMPDIR pointing to a private mktemp directory on /dev/shm.
Skips covered 12 Torch tests, two llama fixtures, Windows SetupAPI, pinned
UPP source and the optional UEFI decompressor.
