# 04 — Linux & Windows Compute Runtime Audit

## 1. Compatibility Root-Cause Classification for GFX900 (Vega 10)

Every GFX900 limitation across modern AI stacks falls into one of four distinct technical categories—never conflate them:

| Layer / Component | Actual Upstream Status (2025–2026) | Root Cause of Failure on Stock Packages | Genuine Native Fix |
|---|---|---|---|
| **Linux `amdgpu` + `amdkfd` (Ubuntu 24.04 Kernel 6.8 / HWE 7.0)** | **NATIVELY SUPPORTED** | None—Vega 10 (`1002:6860`/`6861`) is mature in upstream kernel (`gfx_v9_0.c`, `kfd_device.c`). Only risk is PCIe BAR0 (<16 GiB if BIOS CSM/4G misconfigured) and PCIe atomics/P2P on X99. | Kernel boot params: `amdgpu.ppfeaturemask=0xffffffff pci=realloc` + user in `render,video` groups. |
| **LLVM / Clang AMDGPU Backend & COMGR (ROCm 6.4.4 & 7.2.1)** | **NATIVELY SUPPORTED** | None—AMD Clang 19, 22 (`rocm-7.2.1`), and 23 still compile `-mcpu=gfx900` (`e_flags = 0x12c`, HSA Code Object V4/V5) cleanly! | Pass `-DAMDGPU_TARGETS=gfx900` / `--offload-arch=gfx900`. |
| **ROCm HSA (`libhsa-runtime64.so`) & HIP CLR (`libamdhip64.so`) in ROCm 7.2.1** | **NATIVELY SUPPORTED** | Verified directly in `/tmp/vegarevive-phase11-llama-runtime-7.2.1-final/opt/rocm-7.2.1/lib/`: `libhsa-runtime64.so.1.18.70201` and `libamdhip64.so.7.2.70201` retain full native `gfx900`, `gfx900:xnack-`, `gfx900:xnack+`, `Vega10`, and `gfx9-generic` offload/blit support! | Stock AMD `rocm-7.2.1` runtime packages work out of the box—no HSA/CLR source patch needed! |
| **`rocBLAS` (Tensile) & `RCCL`** | **PRECOMPILED TARGET DROPPED** | AMD removed `gfx900` from binary `.deb`/wheel build matrices to shrink package size; source code still supports `gfx900`. | Rebuild `rocBLAS` (`rmake.py --architecture gfx900`) and `RCCL` (`install.sh --amdgpu_targets gfx900`)—already done and hash-verified in `kyuz0/rocm-toolbox-gfx900:7.2.1`! |
| **PyTorch (`2.10`–`2.12`)** | **PRECOMPILED WHEEL DROPPED + AOTriton Guard** | Official PyTorch ROCm wheels omit `gfx900` fatbins and bundle CDNA/RDNA-only FlashAttention/AOTriton. | Build with `PYTORCH_ROCM_ARCH=gfx900 USE_FLASH_ATTENTION=OFF USE_MEM_EFF_ATTENTION=OFF` (or use TheRock `gfx900` wheels / `kyuz0/pytorch-toolbox-gfx900:v2.11.0-rocm-7.2.1`). |
| **Triton (`3.x`) & `vLLM` (`0.19.1`)** | **ENUM DROPPED + 64 KiB LDS OVERFLOW + MATRIX HARDWARE ABSENCE** | 1. Triton's `TargetUtils.cpp` omitted `GK_GFX900` -> `ISAFamily::VEGA10`.<br>2. `vLLM` V1 `prefix_prefill.py` defaults to `BLOCK_M = 128`, allocating `81,920` bytes of shared memory (> Vega 10's hard **65,536 B (64 KiB) LDS limit**!).<br>3. GFX900 physically lacks MFMA/WMMA matrix cores, `BF16`, `FP8`, and `v_dot4_i32_i8`. | Apply the 25-line `VEGA10` Triton patch + `BLOCK_M = 64` (~49 KiB LDS) + `flash-attention` `BLOCK_N = 16, waves_per_eu = 1` (proven in `kyuz0/vllm-toolbox-gfx900:0.19.1-rocm-7.2.1-aiinfos`). |
| **`llama.cpp` (HIP & Mesa RADV Vulkan)** | **NATIVELY SUPPORTED** | Note: `kyuz0`'s `toolbox.llama.Dockerfile` passes `-DGGML_HIP_ROCWMMA_FATTN=ON`, which is a no-op for `gfx900` (rocWMMA requires `gfx908+`/`gfx1100+`, so `ggml-cuda` automatically compiles its SIMT `flash_attn_ext_f16` / `flash_attn_ext_vec` / `flash_attn_tile` kernels for `gfx900`). | Compile with `-DGGML_HIP=ON -DAMDGPU_TARGETS=gfx900` on ROCm 7.2.1 (Clang 22) or `-DGGML_VULKAN=ON` against Ubuntu 24.04 Mesa RADV (`mesa-vulkan-drivers`). |

---

## 2. Deep Verification of ROCm 7.2.1 & `rocBLAS` Kernel Reachability (Handoff Questions #1 & #2)

### Question 1: Can ROCm 7.2.1 provide a genuinely functional native GFX900 runtime?
**YES.** Our binary inspection of the extracted ROCm 7.2.1 artifacts (`/tmp/vegarevive-phase11-llama-runtime-7.2.1-final/opt/rocm-7.2.1/lib/`) proves:
1. `libhsa-runtime64.so.1.18.70201` explicitly registers ISA triples `amdgcn-amd-amdhsa--gfx900`, `gfx900:xnack-`, `gfx900:xnack+`, and `Vega10`.
2. `libamdhip64.so.7.2.70201` includes `gfx900` and `gfx9-generic` in its runtime target table and `__CLANG_OFFLOAD_BUNDLE__` / `CCOB` handling, plus `libamd_comgr.so.3.0.0` (LLVM 22) compiles runtime HIPRTC kernels natively for `gfx900`.
3. **Why ROCm 7.2.1 Is Markedly Superior to ROCm 6.4.4 for GFX900:**
   Our full scan of all 125 embedded GPU `.hsaco` objects inside `libggml-hip.so` (`6.4.4` vs `7.2.1`, built from the **exact same** `llama.cpp` commit `c08d28d0`) revealed that upgrading from ROCm 6.4.4's **AMD Clang 19** to ROCm 7.2.1's **AMD Clang 22**:
   - Reduced total scratch-spilling GPU kernels across `libggml-hip.so` from **3,898 to 3,722**;
   - **Completely eliminated private scratch allocation (`private_segment_fixed_size: 32..80 -> 0`) across ALL `mul_mat_vec_q<(ggml_type)39, ncols_dst=3..8>` MXFP4 multi-column/MoE decode kernels** (`object-030.hsaco`);
   - **Completely eliminated private scratch allocation (`32..48 -> 0`) across `flash_attn_ext_vec<64, ...>` vector FlashAttention kernels** (`object-121..124`) and `topk_moe_cuda<576>` (`160 -> 0` bytes scratch in `object-048`, trading 61/70 VGPRs + 160B VRAM spill for 99/117 register-resident VGPRs!).

### Question 2: Are the 99 native GFX900 `rocBLAS` objects actually reachable through runtime kernel selection?
**YES—with two critical nuances Codex did not report:**
1. **Verified Reachability Chain:**
   In `/tmp/vegarevive-phase11-llama-runtime-7.2.1-final/opt/rocm-7.2.1/lib/rocblas/library/`:
   - `librocblas.so.5.2.70201` queries the HSA agent's `gfx900` processor name and opens the master lazy catalog `TensileLibrary_lazy_gfx900.dat` (`26,537` bytes, MsgPack).
   - We parsed `TensileLibrary_lazy_gfx900.dat` (`Processor: gfx900`): it indexes **82 sub-catalogs** (`28` architecture-tuned `TensileLibrary_Type_*_gfx900.dat` catalogs + `54` `TensileLibrary_Type_*_fallback.dat` catalogs), plus `Kernels.so-000-gfx900.hsaco` (rocBLAS non-Tensile BLAS1/BLAS2/batched helper kernels).
   - **Every single one of those 82 `.dat` sub-catalogs AND all 99 corresponding `.co` / `.hsaco` code objects (`71` plain ELF `.hsaco` + `28` Zstd-compressed `CCOB` `.co` bundles, every one verified `e_machine=224, e_flags=0x12c` = native `gfx900`) is present in the staged directory!**
2. **Nuance A — Duplicate `.co` vs `.hsaco` Stems (16 Pairs) & Datatype Coverage:**
   - The 28 tuned `*_gfx900` catalogs cover **7 contraction families × 4 transpose layouts (`NN, NT, TN, TT`)**: `SS` (FP32), `DD` (FP64), `CC` (Complex32), `ZZ` (Complex64), `HH` (FP16->FP16), `HH_HPA` (FP16 w/ FP32 High-Precision Accumulate—**critical for LLM FP16 prefill!**), and `HS_HPA` (FP16 in, FP32 out + FP32 accumulate—**used directly by `llama.cpp` `hipblasGemmEx`!**).
   - Why are there `28` `.co` files + `71` `.hsaco` files = `99` files? `54` `*_fallback_gfx900.hsaco` + `1` `Kernels.so-000-gfx900.hsaco` + `28` `*_gfx900.co` (Assembly kernels) + `16` `*_gfx900.hsaco` (Source-compiled HIP fallback kernels inside the tuned `DD`, `HH_HPA`, `HS_HPA`, `SS` families!). Both `.co` and `.hsaco` are valid and indexed by their respective `.dat` catalogs.
   - Notice what has **only** `_fallback` and **no** tuned `_gfx900.co` assembly kernels: `I8I_HPA`, `4xi8I_HPA`, `BB_HPA`, `BS_HPA`. That is expected hardware physics: Vega 10 (`gfx900`) has **no `v_dot4_i32_i8` instruction** (added in Vega 20 `gfx906`) and **no `BF16` hardware support**. Thus `rocBLAS` INT8 GEMM on MI25 falls back to slow generic unpacking, whereas **FP16 HPA (`HH_HPA` / `HS_HPA`) uses hand-tuned Vega 10 `v_pk_fma_f16` / `v_mad_f32_f16` Tensile assembly kernels!**
3. **Nuance B — Staged Runtime Bloat (`librocsolver.so` = 867.7 MB):**
   `libggml-hip.so` only imports 7 BLAS functions: `hipblasCreate`, `hipblasDestroy`, `hipblasSetStream`, `hipblasSgemm`, `hipblasGemmEx`, `hipblasGemmBatchedEx`, `hipblasGemmStridedBatchedEx`, and `hipblasStrsmBatched`. It **never** calls `rocSOLVER`, yet `libhipblas.so.3.2` has a `DT_NEEDED` entry for `librocsolver.so.0`, forcing `rocm/community_runtime.py` to copy an **867.7 MB** library into every staged `llama` directory. Using the full container image directly via Docker (overlayfs shared across containers) avoids duplicating 1.2 GB library trees on disk.

---

## 3. Audit of VegaRevive's Other Runtime Tracks

| VegaRevive Track | Files | Audit Verdict |
|---|---|---|
| **Phase 9/10 Native HIP `llama.cpp` (`inference/hip_deployment.py`)** | `vegarevive-phase9/llama-hip-gfx900-7d58ebd.tar.gz` (76.7 MB) | **SUPERSEDED / REDUNDANT.** Built against experimental TheRock wheel libraries (`3,324` files in `vegarevive-phase4.LNbGYP` = 7.8 GB). `kyuz0`'s ROCm 7.2.1 build uses newer `llama.cpp` (`c08d28d0`) + official ROCm 7.2.1 Clang 22 + full rebuilt `rocBLAS` + `RCCL`. |
| **Phase 2/8/10 Vulkan `llama.cpp` (`bin/llama/`)** | Shipped in SDK `0.11.0-dev` | **KEEP & REFRESH.** Mesa RADV Vulkan on Ubuntu 24.04 (`mesa-vulkan-drivers` 24.2+/25.x) is zero-dependency, supports multi-GPU split without ROCm KFD/BAR issues, and serves as the rock-solid A/B baseline against ROCm 7.2.1 HIP. Needs rebuild at the same `llama.cpp` commit as HIP so benchmarks aren't confounded by `llama.cpp` version skew (`7d58ebd` vs `c08d28d`). |
| **PyTorch (`rocm/torch_lab.py`)** | `therock-torch-eager-lock.json` | **PARTIAL / UNCONFIGURED.** Currently skipped in local tests (`13` skips) because the isolated Torch environment isn't staged. Adopt `kyuz0/pytorch-toolbox-gfx900:v2.11.0-rocm-7.2.1` for full `torch` + `torchvision` + `torchaudio` + rebuilt `rocBLAS`/`RCCL`. |
| **Triton & vLLM (`kernels/triton_probe.py`)** | Phase 4 stub only | **MISSING IN VEGAREVIVE; SOLVED BY COMMUNITY.** VegaRevive has no working Triton `gfx900` patch or `vLLM` build. Adopt the 3-file `ISAFamily::VEGA10` Triton patch + `vLLM` `BLOCK_M = 64` LDS fix from `kyuz0/mi25-gfx900-ai-toolboxes/vllm/`. |
| **ComfyUI (`inference/comfy/`)** | 43 files in repo | **OVER-ENGINEERED CPU STUB.** Tested only weight-free on CPU. `kyuz0/comfy-toolbox-gfx900:latest` already runs Qwen-Image GGUF Q4/Lightning workflows on MI25 with `--lowvram` on PyTorch 2.11 ROCm 7.2.1. |
| **MiniMax H3 & Video (`compute/h3_operators.py`, `video-generation/`)** | NumPy CPU code | **RETIRE / ARCHIVE.** Pure Python/NumPy CPU reference math with no GPU kernels. |
| **Windows Native Drivers & DirectML (`drivers/windows/`, `windows/`)** | `17.Q4` (`REV_01`), `19.Q1.1` (`REV_00`) | **ACCURATE BUT HARDWARE-LIMITED.** Even if `19.Q1.1` (`25.20.15016.9`, Jan 2019, WDDM 2.5 / early DX12) initializes a `REV_00` MI25 on Windows 10/11, a 2019 driver lacks modern DirectML meta-commands (`DML_FEATURE_LEVEL_5_0+` / Vulkan 1.3 cooperative matrix / modern ONNX Runtime DirectML optimizations). For serious Windows Vulkan/DirectML use on MI25, a WX 9100 (`1002:6861`) VBIOS unlocking AMD PRO 24.Q2–26.Q1 is far more capable than a 2019 driver—a truth VegaRevive's docs dance around. |
