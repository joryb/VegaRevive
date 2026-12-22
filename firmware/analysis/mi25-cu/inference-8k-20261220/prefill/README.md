# Qwen4 Vulkan prefill trials · 2026-12-20

Qwen4-35B-A3B Q4_K_M, llama.cpp b13548, 65,536-token allocation, CPU
output weights. Brown is Vulkan0 and Green is Vulkan1. The allocation
alone does not demonstrate full-length retrieval. The earlier 65,212-token
lookup was canceled at 21,061 tokens in 472.70 s (44.55 tokens/s).

## Fixed-length runs

The two CSVs record a batch size of 256, the same 4,028 uncached input
tokens and 256 forced output tokens. Ignoring EOS measures throughput only.
The input token list SHA-256 was
`e753d54a736988bf8e3b2ae4d6e14d55336f1384c8a49e7f78316f4e6850965c`.

| Brown/Green blocks | ub | Prefill t/s | Decode t/s | Brown/Green peak W | Outcome |
|---|---:|---:|---:|---|---|
| 12/28 | 16 | 64.20 | 19.26 | 87/208 | Pass |
| 12/28 | 32 | — | — | 88/251 | Green stop after partial progress of 162.19 t/s at 2,304 tokens |
| 12/28 | 48 | — | — | — | Skipped after stop |
| 13/27 | 24 | 91.04 | 19.32 | 106/214 | Pass |

13/27 is 32.5%/67.5%. It used 6,876/14,306 MiB with peak junction
temperatures of 43/50 °C. Brown came within 2 W of its software stop.
This single short pass does not qualify sustained operation. Both split
and microbatch changed between passes.

## Earlier lookup trials

These used the same inventory with natural stopping. Decode lengths vary.
Values are sampled watts ordered Brown/Green. Stops have incomplete timings.

| Blocks | Batch/ub | Stops W | Peaks W | Outcome |
|---|---|---|---|---|
| 16/24 | 512/128 | 95/234 | 111/71 | Brown stop |
| 16/24 | 256/64 | 95/234 | 109/124 | Brown stop |
| 14/26 | 256/64 | 95/234 | 91/237 | Green stop |
| CPU 14, Green 26 | 256/32 | 95/250 | 6/247 | Correct, 43.54/8.62 t/s prefill/decode |
| 14/26 | 256/32 | 95/250 | 97/235 | Brown stop, partial 151.41 t/s at 1,293 tokens |
| 14/26 | 256/16 | 108/250 | 112/201 | Brown stop |
| 12/28 | 256/16 | 108/250 | 91/209 | Correct, 67.35/10.65 t/s prefill/decode |

Green-only placement initially failed verification before inference. The
corrected launcher counts the output slot and places output weights on host.

## Workstation runner archive

The runners directory preserves local experiment versions. Copy the scripts
into the prepared ai-8k workspace alongside runtime/llama-server, verified
GGUF shards and their .verified markers. The scripts use the sibling
../kernel-155/exp-tree checkout for control.thermal. See the
[8K setup](../README.md) for model and runtime details.

Only run attended with the recorded PCI addresses, sensor mapping,
working forced airflow, vr-wathai service and kernel journal access.
Use python3 sweep3070.py or python3 sweep3268.py for the fixed tests.
Each creates a fresh directory with results.csv. A STOP file in ai-8k
cancels a run. The software samples about every 100 ms and cannot prevent
transient excursions. Hardware caps stayed at 110/260 W. The historical
run-* shell launchers use different thresholds as recorded above.
Keep raw server logs and generated content local.

The current sweep scripts use a 109 W Brown stop and 250 W Green stop.
The fixed-length results above were recorded with 108 W and 250 W stops.

## Completed 64K retrieval with vision enabled

On the guarded server, 12 Brown and 28 Green transformer blocks, CPU output,
batch 8 and microbatch 1, Qwen retrieved the right six-digit code for item
2048 of 4072. The 65,212-token text prompt had zero cached tokens. The
server returned 42 tokens in a total wall time of 1,480.25 seconds.
[Measured timings](live-64k.json) show 44.12 prompt tokens/s and 20.01
generated tokens/s. Session peaks through completion were 44 W and 102 W.
The matching Q8_0 projector was loaded on the CPU. The image recognition
checks were separate from this text retrieval test. This single lookup
does not establish accuracy for all tasks at the context limit.

Run scripts/workstation/verify_context.py from the active AI directory
while the guarded server is idle and attended. The single slot will be
busy for approximately 25 minutes.
