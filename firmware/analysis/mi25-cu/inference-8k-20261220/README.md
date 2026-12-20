# GPT-OSS-20B and Qwen4-35B-A3B on dual MI25 · 2026-12-20

Ubuntu 24.04, kernel 6.8.0-155-generic, VegaRevive 64 CU + MiniDP, RADV.
Used the verified [llama.cpp b13548 Ubuntu x64 Vulkan release](https://github.com/ggml-org/llama.cpp/releases/tag/b13548)
with the Radeon ICD only. The server logs identified Vulkan0 at 03:00.0
(brown) and Vulkan1 at 06:00.0 (green, active desktop). GT 730 excluded.
The server bound to loopback, used a temporary API key and exited after each test.

## Qwen4-35B-A3B Q4_K_M

The [three verified GGUF shards](https://huggingface.co/ggml-org/Qwen4-35B-A3B-GGUF/tree/3491e7cd686ae33d406931faf76db98fc6cb9c06)
total 32.90 GB. See [model and runtime hashes](artifacts.json) and
[run measurements](measurements.json). One logical sequence, 8192 context,
logical batch 32, physical microbatch 1. The layer split is ordered
brown then green. The prompt test ran 8000 input and 128 generated tokens,
with no cache hits or truncation. The separate chat lookup used item 0317
in the same seeded sequence of records as the GPT test. The tokenizers
permit different record counts. These checks do not measure general model quality.

| Split | Offload | Brown / green model MiB | 8000 prompt tok/s | 128 output tok/s | Lookup |
|---|---|---|---:|---:|---|
| 1:2 | 41/41 | 6784 / 13077 | 58.97 | 18.98 | Exact, 197142 in 488 records |
| 2:3 | 41/41 | 8232 / 11629 | 53.93 | 20.17 | Stopped at 108 W on brown |

Prefer 1:2 for this workstation among these two configurations. It completed
the 7868-token lookup and both timed prompts. The first short test generated
40.63 tokens/s, the repeat 38.83. The arithmetic check returned 42.
The 1:2 long test plus lookup peaked at 67 / 208 W and 44 / 64°C junction.
Total measured VRAM peaked at 6888 / 16368 MiB. The green board also drove
the desktop. Green approached full VRAM with either split, even though
the initial allocation estimate was lower. No sustained desktop headroom
is established. Both runs had 11502 MiB CPU-mapped model buffers including
the large per-layer token embedding table. CPU mappings do not imply the
entire table was resident in system RAM.

The 2:3 run completed timed generation and then hit the conservative
105 W brown study stop during the separate retrieval test. It is a partial
result. Neither cap was increased. Both VRAM readings returned to idle and
both PCIe replay counters read zero after testing. The guard stopped all
owned processes. No persistent server was installed.

## GPT-OSS-20B MXFP4

[ggml-org model](https://huggingface.co/ggml-org/gpt-oss-20b-GGUF/tree/41e8a94d15d62070b36cf4553a0250717ecf46b8).
Each row is one timed run. Rates are prompt processing followed by generation,
in tokens/s. Short runs used 256 input and 64 generated tokens. Long runs
used 8,000 input and 128 generated tokens in a single 8,192-token context.
The library inventory was tokenized, trimmed to fit and followed by a
continuation request. Temperature zero, fixed seed, EOS ignored for timed
completions. No prompt cache hits or context truncation in reported tests.
Generation measurements include any model reasoning tokens.

| Device | GPU layers | Short prompt / generation | Long prompt / generation | Peak total VRAM MiB | Peak W | Peak junction °C |
|---|---:|---:|---:|---:|---:|---:|
| Green | 25/25 | 121.39 / 84.38 | — | 11196 | 257 | 60 |
| Green | 18/25 | 46.63 / 32.08 | 35.56 / 22.03 | 8124 | 91 | 39 |
| Brown | 18/25 | 47.95 / 28.59 | 36.32 / 20.63 | 8089 | 61 | 43 |
| Brown | 20/25 | 65.08 / 32.17 | — | 8968 | 75 | 46 |

All listed runs also answered 17 + 25 correctly. The 25-layer green run
reported 10,949 MiB of Vulkan model buffers and a 587 MiB CPU-mapped buffer.
All 25 layers were offloaded. Other rows used CPU layers. All VRAM peaks
include background allocations. Use the matched 18-layer rows for comparisons.
The 25-layer timing with short input does not establish long-run stability.

Two independent servers with one MI25 each and 18 GPU layers used five CPU
threads each. A barrier aligned requests. Brown delivered 21.33 and green
23.45 generation tokens/s. Their sum is not a single-stream measurement.

In a separate chat-template retrieval check, both instances returned exactly
197142 for item 0317 in 863 deterministic inventory records. Each prompt used
7,867 tokens. Green with 22 layers processed 88.96 tokens/s and generated
38.42 tokens/s (231 W, 66°C peak junction). Brown with 18 layers processed
35.64 tokens/s and generated 20.54 tokens/s (62 W, 43°C). This is a single
lookup check, not a general accuracy evaluation.

## Stops and monitoring

The guarded jobs sampled both cards, fan4 tach and PWM, VRAM, SCLK, memory
clock and VDDGFX. The monitor checked driver faults, fan service state and
sample freshness, with a separate watchdog for each process group.
The limits remained 70°C for any GPU temperature, a 105 W software stop on
brown below its 110 W cap, and a 260 W cap on green. Hardware settings unchanged.

The initial 25-layer green run at microbatch 8 stopped at 263 W. A subsequent
logical batch of 1 failed in llama.cpp initialization. A logical batch of 32
and microbatch of 1 worked. Brown stopped at 106 W with 21 layers. These
isolated readings do not measure excursion duration. Both power stops cleaned
up successfully. Do not extrapolate to full offload on brown.

## Reproduction notes

One sequence, 8192 context, eight generation threads and twelve batch threads
unless noted, microbatch 1 and logical batch 32 for successful GPT runs.
Single devices used split mode none. Fit margin was 768 MiB, warmup and
context shift disabled. The guard, rather than the server, enforces cooling
and power conditions. The throughput tests are single observations and share
host CPU resources. See measurements.json for timings, GPU telemetry and
offload evidence. Host telemetry is sampled and is not a wall-power measurement.
