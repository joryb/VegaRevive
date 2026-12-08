# 10 — Independent Principal Engineer Verdict & Phase 12 Prescription

## Direct Answers to the 12 Mandatory Audit Questions

### 1. Is VegaRevive architecturally sound?
**Partially—its safety/provenance core is sound, but its macro-architecture is inverted.**  
The firmware parsers (`firmware/parser/`, `powerplay.py`, `smu9.py`), thermal/tachometer process supervisor (`control/thermal.py`), native HIP/Vulkan C++ probes (`hip/`, `windows/compute/probe.cpp`), and Windows INF `TargetOSVersion`/SignTool verifiers (`drivers/windows/`) are well-engineered. However, surrounding 1,586 lines of real GPU C++/HIP code with **~26,000 lines of Python policy wrappers, receipt validators, synthetic AutoTuners, and 419,000 lines of committed JSON/Ghidra text dumps** before running a single GPU kernel inverted the engineering pyramid.

### 2. Has Codex made any significant engineering mistakes?
**Yes—five substantive technical mistakes (though zero honesty/fabrication violations):**
1. **Misdiagnosed the ROCm 6.4.4 → 7.2.1 `2.25×` GPT-OSS-20B speedup:** Inspected only `ncols_dst=1` (`mul_mat_vec_q<39, 1>`) and missed that ROCm 6.4.4 (Clang 19) spilled **`32–80` bytes/lane to VRAM scratch** across `mul_mat_vec_q<39, 3..8>` and **`32–48` bytes/lane** across `flash_attn_ext_vec<64>`, whereas ROCm 7.2.1 (Clang 22) eliminated **100%** of those spills (`0` scratch!).
2. **Wrote a Phase 11 MXFP4 kernel (`kernels/mxfp4_unpack.h`) that is slower on GFX900 VALU than baseline:** Assumed `v_perm_b32` is expensive and replaced 4 single-cycle `v_perm_b32` instructions with 9 VALU arithmetic instructions (`+31%` VALU cycles, `+1` VGPR) inside an unlinked OpenCL `.o`.
3. **Hard-blocked upward power scaling (`cap < current`) and `pp_table` writes (`control/trial.py:88-89`, `control/adapters.py:86-87`):** Stock MI25 boots capped at **`110 W`** SVI2 socket power (`1100 mV` SoC floor). Forbidding `cap > current` and disabling `/sys/class/drm/cardX/device/pp_table` makes VegaRevive's control layer incapable of un-throttling a stock MI25 on Linux!
4. **Weak hardware qualification bounds (`validation/hardware.py:89-95`, `hip/vram.cpp:22-25`, `validation/platform.py:50`):** Allows a broken `256 MiB` BAR0 to pass `VR-H01`, tests only `0.39%` (`64 MiB`) of `16 GiB` HBM2, and hardcodes `[8, 16, 16]` PCIe widths (failing valid ASUS X99-A M.2/slot sharing configurations).
5. **Blocked container execution & missed the host's live Vega GPU:** Marked OCI execution `BLOCKED` due to missing `podman`, ignoring installed `/usr/bin/docker` and ignoring the live **AMD Raven Ridge Vega `gfx902` GPU (`09:00.0`, `/dev/kfd`)** sitting on this very development machine.

### 3. Is the current project unnecessarily complex?
**Yes.** Shipping `1,125` files in `VegaRevive-SDK-0.11.0-dev.tar.gz` (49% static firmware `.c`/`.json` dumps, 22% JSON receipts, 0 HIP LLM binaries), maintaining 5 separate ROCm/wheel staging engines in `rocm/`, copying an unused `867.7 MB` `librocsolver.so` into `--selection llama`, and chaining 10 nested `verify-phase*.sh` scripts that run 325 tests twice is textbook accidental complexity.

### 4. Are we reinventing existing solutions?
**Yes, on the Linux AI runtime side; No, on the firmware/commissioning/Windows side.**  
`kyuz0/mi25-gfx900-ai-toolboxes` (building on `mixa3607/ML-gfx906` and `ai-infos`) has **already solved and hardware-validated** native `gfx900` builds of ROCm 7.2.1 (`rocBLAS` + `RCCL`), `llama.cpp`, `PyTorch 2.11`, `Triton 3.6` (`ISAFamily::VEGA10`), `vLLM 0.19.1` (`BLOCK_M=64` 64 KiB LDS fix), and `ComfyUI`. Conversely, nobody in the community has VegaRevive's rigorous 3-ROM PowerPlay/VRM/SMU/GOP analyzer, thermal/tachometer process-group watchdog, or Linux `pp_table` soft-PowerPlay generator.

### 5. What would you have done differently from the beginning?
1. **Day 1:** Build a single reproducible Docker/OCI stack (`ROCm 7.2.1` + rebuilt `rocBLAS`/`RCCL` + `llama.cpp` HIP + Mesa RADV Vulkan) and test every kernel immediately on the local `gfx902` Vega APU before MI25 arrival.
2. **Day 2:** Build the CH341A 3-read backup gate, 16 GiB BAR0 + full-15 GiB HBM2 tester, 250 ms thermal/tachometer watchdog, and **Linux sysfs `pp_table` RAM injector** (`110W → 170W–220W`)—avoiding VBIOS flashing entirely for Linux compute.
3. **Never write** synthetic AutoTuners, loopback dashboards, CPU-only MiniMax H3 / video NumPy mocks, or per-phase receipt-validation pyramids before physical GPU measurements exist.

### 6. Which inference backend should we prioritize?
1. **Primary (Single-User & MoE GGUF, 1–3 GPUs):** **`llama.cpp` native HIP on ROCm 7.2.1 (Clang 22)** with `--split-mode layer` (`-sm layer -fa 1`). Outperforms Vulkan by ~37% on `GPT-OSS-20B` (`87.74` vs `~64 t/s`) thanks to Clang 22 zero-scratch MMVQ/FA codegen and `rocBLAS` `HS_HPA`/`HH_HPA` Tensile assembly kernels.
2. **Co-Primary Fallback / A-B Reference:** **`llama.cpp` Mesa RADV Vulkan** (zero ROCm/BAR/KFD fragility; works everywhere).
3. **Batched / Multi-Agent Serving:** **`vLLM 0.19.1` on ROCm 7.2.1** (`TP=2` on two x16 MI25s + 3rd MI25 dedicated to embeddings/reranker/ComfyUI).

### 7. Is custom firmware development worth pursuing?
**NOT for Linux compute performance—YES only as a surgical Phase 4+ option for X99 UEFI GOP (`CSM=Disabled`) and Windows 11 (`1002:6861` WX 9100 modern drivers).**  
On Linux, `/sys/class/drm/cardX/device/pp_table` (`amdgpu.ppfeaturemask=0xffffffff`) unlocks 100% of WX 9100's power/clock/voltage gains in RAM with **zero brick risk**. Furthermore, `AMD.WX9100-padded.rom` (`103c:0b0f`) must be **retired** due to its HP VRM loop mismatch (`regulator_id=8`, `reg 0x94=0x30`) and downgraded SMU9 (`0.13.11.0`). If a VBIOS flash is later tested on one backed-up card for CSM-less UEFI boot or Windows PRO 24.Q2+ drivers, use `AMD.WX9100.16384.180922.rom`'s GOP/ID while preserving MI25's native `VoltageObject_Info` (`0x93=0xa0, 0x94=0x55`), `mc_phyinit` (`0x00013600`), and `fan_parameters` (`0x80`).

### 8. Can MI25 realistically become a useful modern AI accelerator?
**YES—unequivocally, at unmatched price/performance (~$70–$100/card).**  
Three MI25s provide **`48 GiB` of `484 GB/s` HBM2 VRAM** (`1.45 TB/s` aggregate local bandwidth) and **`73.7 TFLOPS` FP16**. With ROCm 7.2.1 + Linux `pp_table` @ `185–200W`, this workstation will realistically run:
- `GPT-OSS-20B MXFP4` at **`~85–100+ t/s`** (single card!),
- `Qwen3.5-35B-A3B` / `Gemma-4-26B-A4B` / `GLM-4.5-Air` MoE models at **`~35–45 t/s`**,
- Dense `32B–70B Q4` models fully in HBM2 at **`~12–22 t/s`**,
- `GPT-OSS-120B` MoE (`48 GiB` HBM2 + `128 GB` quad-channel DDR4 expert offload) at **`~12–20 t/s`**, and
- Parallel FP16 `ComfyUI` image generation across 3 independent 16 GiB cards.

### 9. What is preventing maximum performance right now?
1. **Stock MI25 `110 W` PowerTune socket cap + `1100 mV` SoC voltage floor** (blocked in software by `control/trial.py:88-89` and disabled `pp_table` in `control/adapters.py:86-87`).
2. **Missing hardware `dp4a` (`v_dot4_i32_i8`) on GFX900**, leaving `llama.cpp` quantized dot products running 24 un-fused `v_mul_i32_i24_sdwa` + `v_add3_u32` instructions and unaligned 17-byte `block_mxfp4` loads instead of `v_mad_i32_i24` or `24.6 TFLOPS` packed `v_pk_fma_f16`.
3. **X99 PCIe 3.0 topology without P2P switches** (requires `-sm layer` in `llama.cpp` and `TP=2` + host-staged SHM in `vLLM` rather than naive 3-way tensor parallelism).
4. **Docker OCI execution blocked by `rocm/community.py`'s Podman-only check.**

### 10. What would you prioritize if given full responsibility for the project?
1. Rescue disk space (`/tmp` 12.8 GiB + old phase build dirs) and enable Docker container execution (`rocm/community.py`).
2. Fix the Stock hardware gates (`16 GiB` BAR0 check, `15 GiB` on-GPU HBM2 tester + RAS/AER counters, multimeter 8-pin verification, flexible X99 PCIe widths).
3. Implement guarded **Linux RAM `pp_table` override (`110W → 170W/200W/220W` + `1000 mV` SoC @ 945 MHz HBM2)** and upward `power1_cap` control under active 250 ms thermal/tachometer supervision.
4. Stand up the clean-room `ROCm 7.2.1` Docker stack (`llama.cpp` + `vLLM 0.19.1` w/ Triton `VEGA10` `BLOCK_M=64` + matched-commit RADV Vulkan `llama.cpp`) and validate it live on `09:00.0` (`gfx902`) today, then commission MI25-A, MI25-B, and MI25-C sequentially.
5. Implement the `ggml-cuda` `__gfx900__` `v_pk_fma_f16` / `v_mad_i32_i24` + aligned `dwordx4` MXFP4 patch and benchmark physical speedup.

### 11. Which existing components should be retained, rewritten, or retired?

| Action | Components |
|---|---|
| **RETAIN (High Value)** | `firmware/parser/`, `firmware/powerplay.py`, `firmware/powerplay_edit.py`, `firmware/smu9.py`, `firmware/smu_tables.py`, `firmware/variants.py`, `control/thermal.py`, `control/sysfs.py` (with `pp_table` enabled), `hip/{gfx900_smoke,transfers,rccl_probe,stability}.cpp`, `benchmarks/community.py`, `drivers/windows/`, `windows/compute/probe.cpp`. |
| **REWRITE / FIX** | `validation/hardware.py` (enforce `16 GiB` BAR0 + AER), `hip/vram.cpp` (scale to `15 GiB` on-GPU verify + UMC RAS), `validation/platform.py` (allow X99 `[4..16, 8..16, 16]` widths), `control/trial.py` & `control/adapters.py` (enable `pp_table` RAM upload + upward `power1_cap`), `rocm/community.py` (add Docker Engine support), `kernels/mxfp4_unpack.*` (replace OpenCL `.o` with real `llama.cpp` `ggml-cuda` HIP `__gfx900__` kernel patch), `sdk/bundle.py` & `scripts/verify-phase*.sh` (slim to `<150` operational files, single-pass tests). |
| **RETIRE / ARCHIVE** | `AMD.WX9100-padded.rom` as flash donor (`REJECTED`), `compute/h3_operators.py`, `compute/convrot.py`, `video-generation/*`, `control/{autotune,optimizer,simulation,reservations,schedule}.py`, `rocm/{lab,hip_devel,torch_lab}.py` (superseded by clean-room ROCm 7.2.1 OCI build), and bundling 554 `firmware/analysis/` dumps into the SDK. |

### 12. What is the single highest-value next step?
**Execute Phase 12 as a focused "Pre-Flight Hardening + Live Vega Smoke + Linux Soft-PowerPlay Unlock" sprint:**  
Before plugging in the first MI25, **(1) fix the `16 GiB` BAR0 and `15 GiB` HBM2 qualification gates (`validation/hardware.py`, `hip/vram.cpp`), (2) unlock guarded Linux sysfs `pp_table` + upward `power1_cap` (`110W → 170W–200W`) in `control/`, and (3) enable Docker execution of the ROCm 7.2.1 `llama.cpp` + RADV Vulkan stack (`rocm/community.py`)—verifying real GPU kernel execution right now on this host's onboard Vega `gfx902` (`09:00.0`) so that Day-1 physical MI25 bring-up immediately transitions from Stock baseline to un-throttled `85+ t/s` LLM inference with zero VBIOS flashing risk.**
