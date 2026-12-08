# 05 — GFX900 Performance Potential & Optimization Strategy

## 1. Theoretical Hardware Envelope of AMD Radeon Instinct MI25 (Vega 10 XT, `gfx900`)

All figures below are derived strictly from hardware specifications (`64` Compute Units, `4,096` stream processors, `64` lanes/wavefront, `64 KiB` LDS/CU, `256` VGPRs/SIMD = `65,536` B VGPR file/SIMD) and the decoded VBIOS clocks (`1,500 MHz` peak GFXCLK, `945 MHz` 4,096-bit HBM2):

| Resource / Format | Native Hardware Instruction(s) | Peak Per-Card Rate (@ 1,500 MHz / 945 MHz) | 3 × MI25 Aggregate (Non-Unified) | Hardware Notes |
|---|---|---:|---:|---|
| **FP32 Compute** | `v_fma_f32`, `v_mad_f32` | **12.29 TFLOPS** | 36.86 TFLOPS | Full rate (1 op/lane/clk). |
| **FP16 Packed Compute** | `v_pk_fma_f16`, `v_pk_mul_f16`, `v_pk_add_f16` | **24.58 TFLOPS** | 73.73 TFLOPS | 2× FP32 rate (`Rapid Packed Math`); FP16 accumulator. |
| **FP16 w/ FP32 Accumulate** | `v_mad_f32_f16` (gfx900 mixed) or unpack + `v_fma_f32` | **12.29 TFLOPS** | 36.86 TFLOPS | **NO `v_dot2_f32_f16` or MFMA** (`v_dot2_f32_f16` was added in Vega 20 `gfx906`!). |
| **INT8 Dot Product** | **NO `v_dot4_i32_i8`**; uses `v_mul_i32_i24_sdwa` + `v_add3_u32` or `v_mad_i32_i24` | **~8.19–12.29 TOPS** effective | ~24.6–36.9 TOPS | Major architectural trap: INT8 GEMM is **slower** than FP16 packed math on `gfx900`! |
| **BF16 / FP8 / Matrix Cores** | **NONE** | Unsupported natively | Unsupported | Software conversion to FP16/FP32 required. |
| **HBM2 Memory Bandwidth** | 2 stacks × 4 channels × 512-bit × 1.89 Gbps | **483.84 GB/s** (`~370–410 GB/s` practical) | 3 × 16 GiB (`48 GiB` distributed) | Primary determinant of LLM single-batch token generation (`TG`) speed. |
| **PCIe 3.0 Interconnect** | PCIe 3.0 x16 (`15.75 GB/s` raw) / x8 (`7.88 GB/s` raw) | `~12.2 GB/s` (x16) / `~6.1 GB/s` (x8) | Host-staged via DDR4 (`~68 GB/s`) | 35–60× slower than local HBM2; dictates multi-GPU sharding choice. |

---

## 2. Theoretical vs Community-Reported vs Measured Performance

*(Zero benchmarks are fabricated; sources are explicitly separated.)*

| Workload / Model | Active Bytes Read per Token | MI25 Theoretical Roofline (`@ 380 GB/s` eff. HBM2) | Community Reported (`kyuz0` ROCm 7.2.1 / TPU) | VegaRevive Measured | Bottleneck Analysis |
|---|---:|---:|---:|---|---|
| **`gpt-oss-20b-mxfp4` (MoE, ~3.6B active, 11.27 GiB total, 1 GPU)** | `~2.1–2.4 GB` | `~155–180 t/s` ceiling (pure BW) | **`87.74 t/s` TG128, `380.42 t/s` PP512** (`kyuz0` 7.2.1; `38.95 t/s` on 6.4.4; TPU Vulkan `61.57–64 t/s` @ 170W) | `NOT_RUN` | **Compute + Launch + Unaligned Load Bound:** Active weights are small (~2.2 GB), so `v_mul_i32_i24_sdwa` VALU latency, MoE expert gather, and kernel launch overhead cap TG at ~50% of HBM2 roofline. |
| **`gemma-4-26B-A4B-Q4_K_XL` (MoE, 15.90 GiB, 2 GPUs)** | `~2.6–3.0 GB` | `~125–145 t/s` ceiling | **`36.31 t/s` TG128, `229.10 t/s` PP512** (`kyuz0` 7.2.1) | `NOT_RUN` | Cross-GPU sync + MoE routing + K-quant bit-unpacking VALU overhead. |
| **`Qwen3.5-35B-A3B-Q4_K_XL` (MoE, 20.70 GiB, 2 GPUs)** | `~2.2–2.6 GB` | `~145–170 t/s` ceiling | **`34.55 t/s` TG128, `246.49 t/s` PP512** (`kyuz0` 7.2.1) | `NOT_RUN` | Same as above; ideal candidate for 2-GPU `--split-mode layer` on MI25. |
| **Dense `27B–32B Q4_K_M` (~17–20 GiB, 2 GPUs)** | `~17–20 GB` | **`~19–22 t/s` single-GPU BW**, `~35–40 t/s` 2-GPU pipelined/TP | `vLLM TP=4` `48.46 t/s` batched (`Qwen3.5-27B`) | `NOT_RUN` | **Pure HBM2 Bandwidth + Power Throttle Bound** (must unlock 110W → 170W–200W so MCLK stays locked at `945 MHz` and SoC doesn't throttle!). |
| **`GPT-OSS-120B` (~63 GiB MXFP4, 3 × MI25 48 GiB + Xeon DDR4)** | `~3.5–4.0 GB` active MoE | `~12–22 t/s` (limited by quad-channel DDR4 ~55 GB/s on CPU-resident experts) | Not benchmarked on 3×MI25 | `NOT_RUN` | Keep attention + shared layers + hot experts in `45 GiB` HBM2 (`-ot` tensor overrides in `llama.cpp`), cold MoE experts on `128 GB` quad-channel X99 DDR4! |

---

## 3. Why ROCm 7.2.1 Beat ROCm 6.4.4 by 2.25× on GPT-OSS-20B — And How to Go Faster (Handoff Questions #3 & #4)

1. **Why Codex's `kernels/mxfp4_unpack.h` Should NOT Be Integrated As-Is:**
   - As proven in `01_EXECUTIVE_SUMMARY.md` and `CHECKPOINT.md` (F-02), `v_perm_b32` is a **1-cycle VALU instruction** on GFX900. Replacing two hoisted register-constant `v_perm_b32` lookups with `v_and + v_lshrrev + v_lshlrev + v_sub_u32 + v_xad_u32 + v_xor_b32` **increases inner-loop VALU instruction count and VGPR pressure**, risking re-introducing the exact VGPR/scratch spill penalty that crippled ROCm 6.4.4 (`38.95 t/s`)!
2. **Genuine GFX900 ISA Optimizations for `llama.cpp` (`ggml-cuda`):**
   - **Optimization A — Packed FP16 (`v_pk_fma_f16`) MXFP4 Dot Path (2× Peak Throughput):**
     Instead of quantizing activations to `q8_1` and running **24 slow `v_mul_i32_i24_sdwa` + `v_add3_u32` instructions** per 16 weights (because GFX900 lacks `dp4a`), keep the 16-entry E2M1 table in registers as **pre-scaled IEEE-754 `half` (`fp16`) byte pairs** (`0.0, 0.5, 1.0, 1.5, 2.0, 3.0, 4.0, 6.0` and negatives = 32 bytes = 8 SGPRs!), reconstruct `half2` pairs via `v_perm_b32`, multiply by the E8M0 block scale (`ldexp`), and accumulate against `half2` activations using **`v_pk_fma_f16` (24.58 TFLOPS, 4 FMA ops/instruction!)** with periodic block-level `v_cvt_f32_f16` widening into an `fp32` accumulator! That replaces 24 integer SDWA ops with **8 `v_pk_fma_f16` ops** while preserving block-level FP32 dynamic range.
   - **Optimization B — `v_mad_i32_i24` Accumulation in `ggml_cuda_dp4a` for `__gfx900__`:**
     Even within the existing `q8_1` integer path across **all** GGUF quantization formats (`Q4_K`, `Q5_K`, `Q6_K`, `Q8_0`, `MXFP4`), `ggml-cuda/common.cuh` currently compiles `a*b + c` into separate `v_mul_i32_i24_sdwa` + `v_add3_u32` (24 ops per 16 int8s). Using explicit `v_bfe_i32` / `v_mad_i32_i24` chains reduces multiply-add latency across every quantized format in `llama.cpp`.
   - **Optimization C — Aligned 128-bit Coalesced Loads for `block_mxfp4` (17-byte struct):**
     Because `sizeof(block_mxfp4) == 17` (`1` byte `e8m0` + `16` bytes `qs`), adjacent threads reading `block_mxfp4[i]` hit **unaligned 1-byte and 4-byte global memory transactions** (`global_load_ubyte` + two offset `global_load_dword`s in `community-mxfp4-mmvq-7.2.1.isa:97-98,139`), wasting HBM2 cacheline sectors! Having a 4-lane group cooperatively load `17 * 4 = 68` bytes via aligned `dwordx4` + `dword` and shuffle via `ds_bpermute_b32` / `v_perm_b32` restores full HBM2 coalescing.

---

## 4. Optimal Backend & Multi-GPU Execution Matrix (1, 2, and 3 × MI25 on X99)

| Scenario | Recommended Engine & Flags | Why This Wins on Vega 10 + X99 PCIe 3.0 |
|---|---|---|
| **1 × MI25 (`<= 14.5 GiB` model, e.g., `GPT-OSS-20B MXFP4`)** | `llama.cpp` ROCm 7.2.1 (`-ngl 99 -fa 1 -ctk f16 -ctv f16` or `-ctk q8_0 -ctv q8_0` for 32k+ ctx) + Linux `pp_table` @ `185W–200W` | Zero PCIe traffic; Clang 22 zero-scratch MMVQ + FlashAttention; unlocking `110W → 185W` prevents GFXCLK/SOCCLK throttling during `PP2048`. |
| **2 × MI25 (`15–30 GiB` model, single user)** | `llama.cpp` ROCm 7.2.1 `--split-mode layer` (`-sm layer -ts 1,1 -fa 1`) | Transfers only 1 activation vector (`~8 KiB`) per layer boundary across X99 PCIe 3.0 (`<0.5 ms`/token overhead), completely sidestepping X99's lack of PCIe P2P DMA! |
| **3 × MI25 (`30–45 GiB` model, e.g., `Qwen3.5-35B-Q8` or `70B Q4_K_S`)** | `llama.cpp` ROCm 7.2.1 `--split-mode layer` (`-sm layer -ts 1,1,1`) | Works even when the 3rd X99 slot runs at **PCIe 3.0 x8 (or x4)** and even when `num_attention_heads` (`32` or `64`) is **not divisible by 3** (which breaks `TP=3` in `vLLM` and `-sm row`!). |
| **3 × MI25 (`GPT-OSS-120B` ~63 GiB MoE)** | `llama.cpp` ROCm 7.2.1 `-ngl 99 -sm layer -ot ".ffn_.*_exps.=CPU"` (pinning ~44 GiB of attention + hot layers to 3×MI25 and overflowing remaining MoE routed experts to 128 GB quad-channel DDR4) | MoE activates only 4 of 128 experts per token; CPU executes only ~150 MB of expert weights per token on Xeon E5 AVX2 (`~55 GB/s` quad-channel DDR4) while 3×MI25 handle all attention, KV cache, and shared/top layers in HBM2! |
| **Concurrent Multi-Agent Coding (`vLLM`)** | **2 × MI25 (`TP=2`)** running `vLLM 0.19.1` (`FLASH_ATTENTION_TRITON_AMD_ENABLE=TRUE`, `NCCL_P2P_DISABLE=1` if X99 P2P fails) + **3rd MI25 independent** running embeddings / reranker / draft model / ComfyUI | Avoids `TP=3` head-divisibility failure (`32 % 3 != 0`) and avoids 3-way PCIe ring bottleneck on the x8 slot while maximizing total workstation utility! |
| **Image / Video Generation (`ComfyUI`)** | Single MI25 per job (`PyTorch 2.11` ROCm 7.2.1, FP16 `--force-fp16 --lowvram`, **never BF16**, `rocBLAS` `HH_HPA` Tensile kernels) + dispatch up to 3 parallel jobs across the 3 GPUs | Diffusion UNet/DiT is compute-bound GEMM/Conv (`24.6 TFLOPS` FP16); running 1 image/clip per card scales 3.0× linearly with zero PCIe overhead. |
