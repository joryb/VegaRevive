# VegaRevive LiteRT-LM findings

16 December 2026 · `experimental/litert-lm` · Implementation `a85021a` · Evidence `726db95`

**PARTIALLY VERIFIED.** LiteRT-LM 0.20.1 generated text on a physical AMD
Raven Ridge gfx902 GPU through WebGPU and Mesa RADV without ROCm. The
MI25 and WX 9100 remain untested. Keep this backend opt-in until accuracy,
device placement and sustained operation are established on the workstation.

## What ran

The Ubuntu 24.04 development host exposed an integrated Radeon Vega 11
(1002:15dd) at `0000:09:00.0`. LiteRT identified the Vulkan adapter as
RADV RAVEN. Per-process DRM engine time increased during both requests.
This supports GPU participation but does not establish where every operator ran.

The [raw benchmark record](../benchmarks/litert/gfx902.json) includes the
exact prompts, model revision, SHA-256 and timings. The 343,490,560-byte
Qwen3-0.6B dynamic INT4 export ran with a 256-token context, 12-token
output cap, top-k 1, seed 7 and thinking disabled. Both GPU requests used
one loaded engine, 25 prompt tokens each and nine decode tokens each.

| Backend | Question | Actual answer | Prefill tokens/s | Decode tokens/s | First token | DRM engine delta |
|---|---|---|---:|---:|---:|---:|
| WebGPU | 2+2 | `2 + 2 = 4.` | 90.04 | 40.44 | 302 ms | 489.89 ms |
| WebGPU | 3+5 | `3 + 5 = 8.` | 108.96 | 48.28 | 250 ms | 435.19 ms |
| CPU, two threads | 2+2 | `2.` | 6.26 | 23.30 | 4,034 ms | N/A |

WebGPU initialization took 2.37 s. Peak process RSS was 401,420 KiB and
peak sampled temperature was 65 °C. RSS does not measure dedicated VRAM.
CPU initialization took 5.93 s. The CPU produced three decode tokens.

**Correctness remains open.** The GPU got both sums right but ignored the
number-only format. CPU repeatedly gave the wrong answer to the first
question. Different outputs and short runs preclude a controlled speedup
claim. Compare tokenized prompts, logits and greedy choices at the first
divergence before attributing it to a kernel, sampler or quantization.
No coding-quality, power-efficiency or sustained-throughput claim follows.

## Integration and verification

- The [isolated installer](../inference/install-litert.sh) passed dependency
  checks. The [model registry](../inference/litert-models.json) pins four
  downloads. Only the small Qwen3 checkpoint was acquired.
- The [text runner](../inference/litert.py) supports repeated conversations,
  explicit CPU selection and supervised WebGPU operation. The bounded APU
  test invoked the generation function directly. The final stricter DRM
  checks and stock-board supervisor still need a combined hardware test.
- Local CPU API testing returned HTTP 403 without credentials and HTTP 200
  for authenticated streaming and non-streaming chat. GPU API serving,
  parallel requests, reliable cancellation, tools and multimodal input
  remain unverified or unavailable. H3 generation stays with sd.cpp.
- Offline verification ran 463 tests. 446 passed and 17 were skipped for
  optional Torch environments, llama fixtures, Windows SetupAPI, UPP source
  and UEFI decompression. Three initial packaging errors cleared after
  running the suite with a private temporary directory on /dev/shm.
  Storage safeguards stayed enabled.

## MI25 deployment decision

Start with the small model on one stock-qualified board. Inspect the selected
adapter, process counters, thermal trace and response quality. Repeat on the
second board independently before running separate instances on different
ports. Share the reservation directory. No distributed inference or pooled
VRAM was demonstrated.

| Qwen4-35B-A3B variant | Published GPU GiB | Disk GiB | Decision for one 16 GiB card |
|---|---:|---:|---|
| Q2 Compact | 10.0 | 20.5 | First large candidate after smoke tests |
| Q3 Balanced | 14.1 | 24.9 | Measure remaining KV and workspace capacity |
| Q4 | 16.9 | 27.4 | Exceeds nominal single-card capacity |

These are [publisher estimates](https://huggingface.co/litert-community/Qwen4-35B-A3B).
The export demand-pages roughly 10 GiB of embedding data. Measure RAM pressure,
SSD traffic and cold versus warm requests on X99. Development storage blocked
all three downloads. Long-context retention, heterogeneous scheduling and
matched llama.cpp HIP/Vulkan comparisons remain outstanding.

## Reproduction and references

- [Installation, hardware admission, rollback and source pins](LITERT_LM_COMPATIBILITY.md)
- [Benchmark procedure and limitations](LITERT_LM_BENCHMARKS.md)
- [Model storage and memory](LITERT_LM_MEMORY_OPTIMIZATION.md)
- [Independent GPU assignment](LITERT_LM_MULTI_GPU.md)
- [Authenticated API examples](LITERT_LM_AGENT_INTEGRATION.md)
