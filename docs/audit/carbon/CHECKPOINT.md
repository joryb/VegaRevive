# VegaRevive Independent Audit Checkpoint (`docs/audit/carbon/CHECKPOINT.md`)

**Branch:** `audit/carbon` (forked cleanly from `phase-11` at `4fad3773bae3d9cc7c74a01a5a8fe238921e8eeb`; implementation commit `cfd265d9df0e55f79cafa6bf61c67e3cf5a20f22`; zero existing source files modified).  
**Verified Artifacts:**
- SDK `0.11.0-dev`: `/srv/host/apps/rea/vegarevive-phase11/VegaRevive-SDK-0.11.0-dev-cfd265d.tar.gz` (`23,915,652` bytes, `1,125` manifest members, SHA-256 `8412d9f9ae1fb1eb152f2ad33dcdebf1e0d9e26a0e7b1a6523466336ebc881b3`, byte-exact replay verified).
- Reference ROMs (unchanged):
  - `AMD.WX9100.16384.180922.rom` (`262,144` B): `2008f3ee301577348e030fe1d746b22a8a40cba35cc0439580aa64ea9de5837a`
  - `AMD.WX9100-padded.rom` (`1,048,576` B): `f349ff60f39c98c62a6f89842bb9ca29231174b1a840f1af16811e89da831779`
  - `firmware/reference/mi25-community.local.rom` (`1,048,576` B): `9d00a3517f5dc998684237dca314df52bee1d0f1d04d082b2bf928351c2b8f26`
- CI Runs Verified via GitHub API: `48166724153` & `48166724152` (`cfd265d`: `success`); `48167356747` & `48167356724` (`4fad377`: `success`).
- Local `unittest` Run Verified: `426` tests discovered (`19.04s`), `0` failures.

---

## 1. Major Engineering Findings Codex Overlooked

### F-01: Root Cause of ROCm 7.2.1's 2.25× GPT-OSS-20B Speedup (`38.95 → 87.74 t/s`) — Scratch Spills in Multi-Column MXFP4 & FlashAttention Vec Kernels
- **What Codex did:** Disassembled only `mul_mat_vec_q<(ggml_type)39, 1, false, false>` (`ncols_dst=1`, 248 vs 249 insns, 0 scratch in both ROCm 6.4.4 and 7.2.1) and concluded static ISA differences could not explain `kyuz0`'s `38.95 → 87.74 t/s` jump (`docs/PHASE11_REPORT.md:56-62`).
- **What we found:** Scanning `.note` metadata across all **125 embedded GFX900 `.hsaco` objects** in `/srv/host/apps/rea/vegarevive-phase11/loader-{6.4.4,7.2.1}-final/application/libggml-hip.so` (`object-030.hsaco` and `object-121..124.hsaco`, both built from identical `llama.cpp` commit `c08d28d08871715fd68accffaeeb76ddcaede658`) reveals:
  1. In **ROCm 6.4.4 (AMD Clang 19)**, **every multi-column specialization `mul_mat_vec_q<(ggml_type)39, ncols_dst=3..8>` allocates VRAM-backed private scratch memory** (`private_segment_fixed_size = 32, 48, 48, 64, 64, 80` bytes/lane!), `ELi2` uses `3,072` B LDS (vs `1,024` B in 7.2.1), `topk_moe_cuda<576>` spills `160` B/lane (`object-048`), and **all `flash_attn_ext_vec<64, ...>` vector decode kernels (`object-121..124`, head_dim=64 = GPT-OSS-20B!) allocate `32–48` B/lane of private scratch**!
  2. In **ROCm 7.2.1 (AMD Clang 22)**, **`private_segment_fixed_size` drops to `0` across ALL TWELVE `mul_mat_vec_q<MXFP4, 1..8>`, `topk_moe_cuda<576>`, and `flash_attn_ext_vec<64>` kernels**, and total scratch-using kernels across `libggml-hip.so` drop from `3,898` to `3,722` (`mul_mat_q_stream_k_fixup<39>` spills also drop 50–80%, e.g., `44B/15 spills → 8B/1 spill`).
  3. Eliminating per-workitem VRAM scratch traffic in GPT-OSS-20B's active decode kernels (`head_dim=64` `flash_attn_ext_vec` + multi-token/expert `mul_mat_vec_q<39>`) directly removes a severe HBM2 bandwidth/latency stall on Vega 10.

### F-02: Codex's Phase 11 MXFP4 Primitive (`kernels/mxfp4_unpack.h`) Actually Increases VALU Cycles (+31%) and VGPR Pressure
- **Evidence:** Disassembly of `/srv/host/apps/rea/vegarevive-phase11/runtime-audit/kernel-final/mxfp4.o` (`mxfp4_table` vs `mxfp4_signed_magnitude` and `__clang_ocl_kern_imp_*`).
- **Defect in Codex's assumption:** Codex treated `v_perm_b32` like an expensive crossbar/LDS op and replaced 4 of 6 `v_perm_b32` ops with packed two's-complement sign arithmetic (`((magnitude ^ (high - signs)) + signs) ^ high`). On GFX900 (Vega 10), **`v_perm_b32` is a standard 1-cycle (4 clk/wave64) full-rate VALU instruction**—the exact same throughput as `v_and_b32` or `v_xor_b32`!
- **Measured ISA impact:**
  - Unpacking 8 nibbles in `mxfp4_table` executes **13 VALU ops** (7 bit-ops + 6 `v_perm_b32`) using **9 VGPRs** (`v0..v8` in `__clang_ocl_kern_imp_mxfp4_table`).
  - Codex's `mxfp4_signed_magnitude` executes **17 VALU ops** (15 bit/arith ops including `v_sub_u32` + `v_xad_u32` + 2 `v_perm_b32`) using **10 VGPRs** (`v0..v9` in `__clang_ocl_kern_imp_mxfp4_signed_magnitude`). Code bytes only shrank (`184 → 160`) because two 64-bit literal `s_mov_b32 / v_mov_b32` negative-table loads (`0xf4f8fafc`, `0xfdfeff00`) were hoisted out—which in a real `llama.cpp` loop (`community-mxfp4-mmvq-7.2.1.isa:85-88`) are **loop-invariant** (`s4, s5, v8, v9` initialized once outside the K-loop!). Inside the K-loop, Codex's formula would turn **32 VALU ops into 34–40 VALU ops per 32 weights**—a **net regression**!
- **What actually bottlenecks `llama.cpp` MXFP4 on GFX900 (`community-mxfp4-mmvq-7.2.1.isa:96-175`):**
  1. GFX900 lacks `v_dot4_i32_i8` (added in GFX906 MI50/MI60), so `ggml`'s `ggml_cuda_dp4a` emits **16 `v_mul_i32_i24_sdwa` + 8 `v_add3_u32` = 24 VALU instructions** per 4 int32 words (`ba3e4..ba4a0`), when **`v_mad_i32_i24` with SDWA or unpacked `v_mad_i32_i24` chains** can fuse multiply-accumulate (`16` insns instead of `24`, saving 33% of dot-product VALU ops!).
  2. Memory loads per iteration issue narrow split requests (`global_load_dword v17` offset:1, `global_load_dword v18` offset:5, `global_load_ubyte v11` for `block_mxfp4` which is 17 bytes unaligned!) instead of aligned 32-bit/128-bit cooperative wave reads + `ds_swizzle_b32` / register byte extraction.
  3. Furthermore, `mxfp4_unpack.cl` was compiled as an unlinked OpenCL 1.2 relocatable `.o` (`elf_type: 1`)—useless to `llama.cpp`'s HIP C++ `mmvq.cu`.

### F-03: Three-ROM Deep Audit — `AMD.WX9100-padded.rom` Is an Older HP OEM Variant With Incompatible VRM Tuning & Downgraded SMU9
- **Evidence:** Direct byte-level decoding of `VoltageObject_Info` (`0x20`), `VRAM_Info` (`0x1c`), `PowerPlayInfo` (`0x0f`), and `$PSP` (`0x09`) across `wx`, `wx_padded`, and `mi25`.
- **Overlooked findings:**
  1. **VRM / IR35217 Loop Mismatch in `wx_padded`:** Both AMD WX 9100 (`D05101`, `1002:0c1e`) and AMD MI25 (`D05135`, `1002:0c35`) use `regulator_id = 0x1a` (26) on I²C slave `0x60` (Infineon IR35217), differing only in server current/OCP scaling (`reg 0x94: 0x7b vs 0x55`, `reg 0x93: 0x85 vs 0xa0`). HP's `wx_padded` (`D05103`, `103c:0b0f`) changes `regulator_id` to `0x08` AND writes `reg 0x94 = 0x30`. Flashing `wx_padded` onto an AMD reference MI25 misconfigures VRM telemetry/loop scaling.
  2. **Downgraded Firmware in `wx_padded`:** `$PS1` header inspection at `0x2d000` shows `wx_padded` runs older SMU9 `0.13.11.0` (vs `4.2.0.1` in `wx`), older UMC ucode `12969618` (vs `12969620` in both `wx` and `mi25`), lower max DCEFCLK (`800 MHz` 3-state vs `900 MHz` 4-state in `wx` and `mi25`), and older Fan rev 11. **`wx_padded` has zero performance upside and must be retired as a flash candidate.**
  3. **HBM2 Identity & Resolution of UMC PHY Bit 15 (`0x0001b600` vs `0x00013600`):** `814` of `816` bytes in `VRAM_Info` are identical across all three ROMs—all use **Samsung 8-Hi HBM2 `KHA883901B_CL17_WL6` @ `945 MHz` (`1350 mV` MVDD)**. Both `mi25` and `wx_padded` use `mc_phyinit` selector 0 = `0x00013600` (register `0x01000000` via indirect UMC PHY index/data `0x15c88`/`0x15c89`), while later `wx` (`180922`) sets bit 15 (`0x0001b600`). Any MI25-targeted VBIOS table edit should keep MI25's native `0x00013600`.
  4. **Why Stock MI25 (`D0513500.Q3D`) Throttles Heavily (3 Compounding Causes):**
     - `power_tune.socket_power_limit = 110 W` (SVI2 package power, vs `170 W` on WX 9100; `tdc_limit = 300 A` on both).
     - `mclk` @ 945 MHz forces `soc_voltage_index = 5` (`1100 mV`) on MI25 vs `index = 3` (`1000 mV`) on WX 9100 (`+21%` SoC dynamic power wasted!).
     - `gfxclk` states `0..6` are shifted down `150–250 MHz` at equal voltage indices (`1138 MHz` vs `1348 MHz` at `index 4` / `1050 mV`).
  5. **MI25 Upper 768 KiB SPI Flash (`0x40000..0x100000`) Contains 12 Signed `$PS1`/Enterprise Payloads:** Unlike zero-padded `wx_padded`, stock MI25 has `23` `$PSP` entries spanning `0x000000..0x0e7000` (including Secure OS `type 0x02`, SMU9 sec `type 0x13`, MxGPU/RAS `0x0c..0x10`, `0x2a..0x2c`, VCE/UVD `type 0x06`, DRV `type 0x12`). All `$PS1` entries are hardware-RSA-signed (unmodifiable), whereas `PSP type 0x04` (`0x000000`, legacy ATOM BIOS + PowerPlay + UEFI GOP) is **unsigned**.

### F-04: Linux RAM `pp_table` Soft-PowerPlay Injection Makes SPI Flashing Unnecessary for Linux Performance
- On Ubuntu 24.04 (`amdgpu.ppfeaturemask=0xffffffff`), writing a 661-byte patched MI25 `PowerPlayInfo` binary to `/sys/class/drm/cardX/device/pp_table` updates `socket_power_limit` (`110W → 170W/200W/220W`), lowers `mclk[3].soc_voltage_index` (`5 → 3`), and restores WX 9100's GFXCLK frequency/voltage curve **in kernel RAM with zero SPI flash risk and automatic reset on reboot**.
- Yet `control/adapters.py:86-87, 117` hardcodes `pp_table` as `"DISABLED"` and `control/sysfs.py:138` refuses even to read `pp_table`!

### F-05: ROCm 7.2.1 Native GFX900 & `rocBLAS` Reachability Confirmed (Plus Container / Bloat Fixes)
- **ROCm 7.2.1 Runtime Viability:** Confirmed in `libhsa-runtime64.so.1.18.70201` and `libamdhip64.so.7.2.70201`—upstream ROCm 7.2.1 still natively supports `gfx900` / `gfx900:xnack-` / `Vega10`. Only `rocBLAS` and `RCCL` needed `gfx900` rebuilds.
- **`rocBLAS` Reachability:** Verified `TensileLibrary_lazy_gfx900.dat` (`26,537` B) in ROCm 7.2.1 cleanly indexes all **82 `.dat` sub-catalogs** (`28` tuned `*_gfx900.dat` covering `SS`, `DD`, `CC`, `ZZ`, `HH`, `HH_HPA`, `HS_HPA` + `54` `*_fallback.dat`) and all **99 native `gfx900` `.co`/`.hsaco` objects** (`e_flags = 0x12c`). Note: INT8 (`I8I`/`4xi8I`) and BF16 (`BB`/`BS`) have only `_fallback` kernels because GFX900 lacks hardware `v_dot4_i32_i8` and `BF16` instructions—meaning **FP16 HPA (`HH_HPA` / `HS_HPA`) is the fast GEMM path on MI25**.
- **Missed Host Capability:** `/usr/bin/docker` is installed on this host (`jb` is in group `docker`), AND this host has a live **Vega GFX902 GPU (`09:00.0`, `1002:15dd`, 11 CUs, `/dev/kfd`, `/dev/dri/renderD128`)** sharing Vega 10's exact scalar/VALU ISA! Codex marked container execution `BLOCKED` only because `rocm/community.py` insisted on rootless `podman` (`kernel.apparmor_restrict_unprivileged_userns = 1`).

---

## 2. Confirmed Repository & Code Defects

1. **`control/trial.py:88-89` & `control/adapters.py:143-145`:** Enforces `cap < current`, **prohibiting raising `power1_cap` above MI25's throttled 110W boot cap** even with a valid thermal policy!
2. **`control/adapters.py:86-87` & `control/sysfs.py:138`:** Blocks reading and writing `/sys/class/drm/cardX/device/pp_table` (soft PowerPlay).
3. **`validation/hardware.py:89-95` (`pass_h01`):** Accepts *any* non-zero memory BAR (`256 MiB` small BAR passes!) instead of verifying **16 GiB (`>= 0x400000000`) BAR0** required for ROCm KFD large-aperture operation on MI25.
4. **`hip/vram.cpp:22-25`:** Defaults to `64 MiB` and hard-rejects `--bytes > 268435456` (`256 MiB`), leaving **98.4%–99.6% of each 16 GiB HBM2 stack (8 channels) untested** during commissioning.
5. **`validation/platform.py:50`:** Hardcodes `sorted(link_width) == [8, 16, 16]`; ASUS X99-A shares `PCIEX16_3` lanes with M.2/USB3.1 (often negotiating `[4, 16, 16]` or `[8, 8, 16]`), causing a false `BLOCKED` status.
6. **`rocm/community_runtime.py` (`--selection llama`):** Copies unused `librocsolver.so.0.7.70201` (`867.7 MB` = 71.5% of staged runtime!) into every staged environment while `/srv/host` has only `6.4 GiB` free (`90%` full) and `/tmp/vegarevive-phase11-runtime` holds `12.8 GiB` on `/` (`93%` full, `4.0 GiB` free!).
7. **SDK `0.11.0-dev` Bloat (`sdk/bundle.py`):** Ships `1,125` files including `554` static `firmware/analysis/` dumps (`425` Ghidra `.c` files + duplicate multi-MB JSONs), `248` JSON receipts, and **zero HIP `llama.cpp` binaries** (only Phase 10 Vulkan binaries).
8. **Dead-End CPU Simulation Code:** `compute/h3_operators.py`, `compute/convrot.py`, `video-generation/*`, and `control/{autotune,optimizer,simulation}.py` (~4,500+ LOC) run synthetic NumPy/dict math with zero GPU execution path, while `tests/` spends `31.9%` (`136/426`) of tests on symlink/FIFO/PAX-tar/receipt guardrails and `scripts/verify-phase11.sh` re-executes `325` subset tests twice.

---

## 3. Proposed Performance Strategy for 3 × MI25 on X99

- **Theoretical Ceiling per MI25 (`1500 MHz` GFXCLK, 64 CUs / 4,096 FP32 ALUs, `945 MHz` 4096-bit HBM2):**
  - **FP32:** `12.29 TFLOPS` | **Packed FP16 (`v_pk_fma_f16`):** `24.58 TFLOPS` | **FP16 w/ FP32 Accumulate (`v_mad_f32_f16`):** `12.29 TFLOPS` | **INT8 (`v_mad_i32_i24`, NO `dp4a`):** `~12.29 TOPS` effective | **HBM2 Bandwidth:** `483.84 GB/s` theoretical (`~360–410 GB/s` achievable stream/copy).
- **Backend Priority:**
  1. **Single-User GGUF / MoE LLMs (`GPT-OSS-20B`, `Qwen3.5-35B-A3B`, `GLM-4.5-Air`, `GPT-OSS-120B` hybrid):** **`llama.cpp` on ROCm 7.2.1 (Clang 22)** primary; **Mesa RADV Vulkan (`llama.cpp`)** secondary baseline (especially valuable if X99 PCIe BAR/KFD hits quirks).
  2. **Batched / Multi-Agent / Coding Serving (`TP=2` or `TP=3`—note `TP=3` requires Attention Head divisibility, so `TP=2` + 1 independent embedding/draft/ComfyUI GPU or Pipeline Parallel `PP=3` is optimal for 3 cards!):** **`vLLM 0.19.1` on ROCm 7.2.1** using `kyuz0`'s patched Triton (`ISAFamily::VEGA10` + `BLOCK_M=64` 49 KiB LDS fix + `RCCL` `gfx900`).
- **X99 Multi-GPU Reality (`ASUS X99-A` + `Xeon E5-2680v4/2690v4` + `PCIe 3.0`):**
  - Haswell-E/Broadwell-E root ports frequently fail or crawl on PCIe peer-to-peer (`P2P`) BAR transfers without a PLX switch, and ROCm KFD disables P2P on non-whitelisted X99 chipsets (`HSA_ENABLE_PEER_SDMA=0` / `NCCL_P2P_DISABLE=1` host-staged SHM ring via `128 GB` quad-channel DDR4 @ `~68 GB/s` gives ~`11–12 GB/s` PCIe 3.0 x16 host-staged bandwidth).
  - For single-stream LLM inference across 3 × MI25, **`llama.cpp --split-mode layer` (`-sm layer`)** transfers only 1 hidden-state vector (`4–8 KiB` per layer!) across PCIe, losing `<3%` throughput vs NVLink, whereas `--split-mode row` (`TP`) triggers `48+` all-reduces per token over PCIe 3.0. **Always default to `--split-mode layer` for 2–3 GPU `llama.cpp`, and reserve `TP=2` + `GPU2` independent model (e.g., coder + embedding/reranker/ComfyUI) for `vLLM`.**
- **Real GFX900 Kernel Optimizations Worth Writing (in `llama.cpp` HIP):**
  1. Fuse `v_mul_i32_i24_sdwa` + `v_add3_u32` in `ggml_cuda_dp4a` (`ggml-cuda/common.cuh`) for `__gfx900__` using `v_mad_i32_i24` (cuts dot-product VALU instructions by 33%) OR unpack MXFP4 E2M1 nibbles directly to packed `half2` and execute full-rate **`v_pk_fma_f16` (24.6 TFLOPS!)** against `half2` activations during MMVQ/MMQ!
  2. Vectorize `block_mxfp4` global loads (`dwordx4` + register align instead of unaligned byte/dword loads).

---

## 4. Prioritized Phase 12 Recommendations

- **P0-1 (Disk & Cache Rescue):** Move `/tmp/vegarevive-phase11-runtime` (12.8 GiB) off `/` (`93%` full) or prune obsolete `vegarevive-phase4..10` scratch dirs (~25 GiB reclaimable after hash verification) so builds don't crash the host.
- **P0-2 (Hardware Qualification Fixes Before First Boot):**
  - Update `validation/hardware.py:pass_h01` to verify `BAR0 >= 16 GiB` (`0x400000000`) and warn explicitly if CSM/Above-4G-Decoding shrunk BAR0 to `256 MiB`.
  - Update `hip/vram.cpp` to test up to **90–95% of free VRAM (`14.5–15.5 GiB`)** in strided chunks across all 8 HBM2 channels, not `64–256 MiB`.
  - Relax `validation/platform.py:50` from hardcoded `[8, 16, 16]` to accept `[4..16, 8..16, 16]` with bandwidth warnings.
  - Retire `AMD.WX9100-padded.rom` (`103c:0b0f`) as an unsafe HP VRM variant.
- **P1-1 (Linux Soft-PowerPlay `pp_table` & Upward `power1_cap` Unlock):**
  - Enable guarded `pp_table` generation (`firmware/powerplay_edit.py` -> 661-byte MI25 `pp_table` with `170W/200W/220W` socket cap + WX 9100 GFXCLK/SOCCLK voltage indices, keeping MI25 VRM/HBM/fan flags) and allow upward `power1_cap` writes under active `control/thermal.py` supervision.
- **P1-2 (Adopt Docker/OCI `kyuz0` ROCm 7.2.1 Stack + Matched-Commit Vulkan Baseline):**
  - Add Docker (`--device=/dev/kfd --device=/dev/dri`) runtime support to `rocm/community.py` alongside Podman; strip `librocsolver.so` dependence or run directly from `kyuz0/llamacpp-toolbox-gfx900:rocm-7.2.1` and `vllm-toolbox-gfx900:0.19.1-rocm-7.2.1-aiinfos`.
  - Build Vulkan `llama.cpp` at the **exact same git commit (`c08d28d0`)** for apples-to-apples HIP vs RADV Vulkan benchmarks.
- **P2-1 (Real `llama.cpp` GFX900 Kernel Patch — `v_pk_fma_f16` / `v_mad_i32_i24` MXFP4):**
  - Replace standalone `kernels/mxfp4_unpack.cl` with an actual `ggml-cuda` HIP patch for `gfx900` benchmarking `v_pk_fma_f16` packed FP16 vs `v_mad_i32_i24` int8 dot products on physical Vega silicon (can be pre-tested today on host `09:00.0` `gfx902`!).
- **P3-1 (SDK & Repo Consolidation):**
  - Prune `firmware/analysis/rea-wx9100` `.c` dumps and historical `benchmarks/phase2..10` receipts from `sdk/bundle.py`, cutting SDK manifest count from `1,125` to `<150` operational files, and flatten `scripts/verify-phase*.sh` so tests run once (`426` tests in `19s`, not `751` runs).

---

## 5. Completed vs Remaining Audit Deliverables & Exact Resume Instructions

### Deliverable Status under `docs/audit/carbon/`
- [x] `01_EXECUTIVE_SUMMARY.md` — **COMPLETE** (saved on disk)
- [x] `02_REPOSITORY_AUDIT.md` — **COMPLETE** (saved on disk)
- [x] `03_FIRMWARE_AUDIT.md` — **COMPLETE** (saved on disk)
- [x] `04_RUNTIME_AUDIT.md` — **COMPLETE** (saved on disk)
- [x] `05_PERFORMANCE_STRATEGY.md` — **COMPLETE** (saved on disk)
- [x] `06_COMMUNITY_COMPARISON.md` — **COMPLETE** (saved on disk)
- [x] `07_HARDWARE_QUALIFICATION.md` — **COMPLETE** (saved on disk)
- [x] `08_RECOMMENDED_ROADMAP.md` — **COMPLETE** (saved on disk)
- [x] `09_CAPABILITY_MATRIX.md` — **COMPLETE** (saved on disk)
- [x] `10_INDEPENDENT_VERDICT.md` — **COMPLETE** (saved on disk)
- [x] `CHECKPOINT.md` — **COMPLETE** (this file)

### Exact Instructions to Resume for Phase 12 Implementation
1. Verify branch: `git -C /srv/host/apps/rea/VegaRevive status -sb` (currently on `audit/carbon` forked from `phase-11` `4fad377`; zero existing source files modified; `main` and `phase-11` untouched).
2. Review `docs/audit/carbon/10_INDEPENDENT_VERDICT.md` and `08_RECOMMENDED_ROADMAP.md` (`P0-01`..`P0-03`, `P1-01`..`P1-02`, `P2-01`..`P2-02`) before creating `phase-12`.
