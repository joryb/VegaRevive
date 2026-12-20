# 16K and 32K Qwen4-35B-A3B Q4_K_M retrieval · 2026-12-20

The [verified 16/24 profile](../README.md) passed both fresh-context tests.
One sequence per server, b13548 Vulkan, output weights on host, logical
batch 8, microbatch 1. The prior power, thermal, cooling and watchdog checks
stayed active. Only the context, test inputs and time allowance changed.
[Measurements](context-results.json) include device telemetry and lookup timing.

| Context | Prompt tokens | Uncached processing | Output tokens | Generation tok/s | Peak VRAM MiB brown / green |
|---|---:|---:|---:|---:|---:|
| 16384 | 16060 | 356.62 s | 25 | 20.45 | 7960 / 11925 |
| 32768 | 32444 | 739.95 s | 42 | 19.95 | 8132 / 12177 |

A seeded random inventory (Python Random, seed 8129 + context size) supplied
six-digit codes. A binary search on the rendered template kept the prompt
near the context limit with room for 256 output tokens. Each server returned
the exact code for a middle record (512 of 1000 or 1024 of 2024), with no
cached input and context shifting disabled. Generation rates include model
reasoning and reflect short outputs. One successful retrieval per size does
not qualify general long-document accuracy, multiple clients or sustained use.
Neither run changed the default 8K launcher.
