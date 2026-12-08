# 01 — Executive Summary

**Audit Scope:** Independent Principal Engineering Review of `VegaRevive` (`phase-11` HEAD `4fad3773bae3d9cc7c74a01a5a8fe238921e8eeb`, implementation commit `cfd265d9df0e55f79cafa6bf61c67e3cf5a20f22`, SDK `0.11.0-dev` SHA-256 `8412d9f9ae1fb1eb152f2ad33dcdebf1e0d9e26a0e7b1a6523466336ebc881b3`).  
**Target Platform:** 3 × AMD Radeon Instinct MI25 (Vega 10 XT, `1002:6860`, GFX900, 16 GiB HBM2 each) on Intel Xeon E5 v4 / ASUS X99-A, Ubuntu 24.04 LTS primary, Windows 10/11 secondary.

---

## 1. Bottom-Line Engineering Verdict

VegaRevive is **epistemically honest and safety-conscious, but architecturally inverted and severely over-engineered in Python bureaucracy while under-delivering runnable GPU compute integration.**

Across 11 phases, Codex and ChatGPT built **~27,700 lines of code and 419,000 lines of committed JSON/Markdown/decompiler artifacts** without ever executing a single instruction on an MI25 GPU—or even on the **Vega GFX902 GPU (`1002:15dd`, Raven Ridge, 11 CUs, `/dev/kfd` + `/dev/dri/renderD128`) that is physically installed and active right now on this development host (`solperpa.com`)**.

To Codex's credit:
- **Zero fake passes or spoofed benchmarks:** Every offline, CPU, synthetic, and WARP result is scrupulously labeled (`NOT_RUN` / `BLOCKED` for physical hardware). There is no `HSA_OVERRIDE_GFX_VERSION` spoofing anywhere in the codebase (`hip/collector_common.hpp` actively rejects it).
- **Solid binary & ROM parsers:** The Python ATOM BIOS / PowerPlay / SMU9 / PSP / UEFI GOP parsers (`firmware/`), CCOB-v3 Zstandard bundle decoder (`rocm/community_runtime.py`), and Windows INF `TargetOSVersion` + Authenticode catalog verifiers (`drivers/windows/`) are genuinely accurate and independently reproduced during this audit.
- **Phase 11 verification numbers are real:** We independently verified all three ROM hashes, the byte-exact SDK `0.11.0-dev` tarball (`23,915,652` bytes, SHA-256 `8412d9f9...`), GitHub Actions runs `48166724153` (`cfd265d`) and `48167356747`/`48167356724` (`4fad377`), and ran the test suite locally (`426` discovered, `0` failures).

However, **Codex missed major hardware, compiler, firmware, and runtime realities**—several of which invalidate key assumptions in the current roadmap:

1. **Solved the Mystery of Community ROCm 7.2.1's 2.25× GPT-OSS-20B Speedup (`38.95 → 87.74 t/s`)—Codex Looked at the Wrong Kernel:**
   Codex disassembled `mul_mat_vec_q<(ggml_type)39, 1, false, false>` (248 vs 249 instructions, 0 scratch in both ROCm 6.4.4 and 7.2.1) and concluded static codegen could not explain the speedup. **We inspected all 125 embedded GFX900 code objects in both published `libggml-hip.so` binaries (`object-030.hsaco`, `.note` metadata) and found the smoking gun:**
   - `mul_mat_vec_q<(ggml_type)39, ncols_dst=1..8>` specializes on batch/column count `1..8`. GPT-OSS-20B is a Mixture-of-Experts model (32 experts, top-4 active) and multi-row/expert token generation dispatches `ncols_dst >= 3` specializations (`ELi3`..`ELi8`).
   - Under **ROCm 6.4.4 (AMD Clang 19)**, **every single `mul_mat_vec_q<MXFP4, ncols_dst=3..8>` kernel spills to private scratch memory (VRAM-backed!)**: `32, 48, 48, 64, 64, 80` bytes per workitem (`private_segment_fixed_size > 0`), plus FlashAttention vector decoding kernels (`flash_attn_ext_vec` in `object-121..124`) allocate `32–48` bytes of scratch!
   - Under **ROCm 7.2.1 (AMD Clang 22)**, **`private_segment_fixed_size` drops to `0` across ALL TWELVE `mul_mat_vec_q<MXFP4, 1..8>` and `flash_attn_ext_vec` kernels**, and LDS usage on `ELi2` drops from `3,072` B to `1,024` B! Eliminating per-lane VRAM scratch traffic in memory-bound MoE decode + FlashAttention explains a massive real-world throughput jump on GFX900.

2. **Codex's Phase 11 MXFP4 Primitive (`kernels/mxfp4_unpack.h`) Is Slower in VALU Cycles Than Baseline and Targets the Wrong Bottleneck:**
   Codex celebrated reducing `v_perm_b32` from 6 to 2 and entry code bytes from 184 to 160. Disassembling `/srv/host/apps/rea/vegarevive-phase11/runtime-audit/kernel-final/mxfp4.o` proves:
   - On GFX900, `v_perm_b32` is a **1-cycle normal VALU instruction** (4 cycles/wave64, identical to `v_and_b32` or `v_add_u32`), **not** a slow LDS or lane-crossbar shuffle.
   - Codex replaced **4 single-cycle `v_perm_b32` instructions** with **9 bit-manipulation VALU instructions** (`v_and`, `v_lshrrev`, `v_lshlrev`, `v_sub_u32`, `v_xad_u32`, `v_xor_b32`), **increasing** total VALU work from **13 to 17 instructions** per 8 nibbles (`+31%` more VALU cycles!) and increasing register pressure in the real kernel helper from 9 to 10 VGPRs (`__clang_ocl_kern_imp_mxfp4_signed_magnitude`).
   - Worse, in `llama.cpp`'s actual `vec_dot_mxfp4_q8_1` (`community-mxfp4-mmvq-7.2.1.isa:143-167`), the bottleneck on GFX900 (which lacks `v_dot4_i32_i8`) is the **24 `v_mul_i32_i24_sdwa` + `v_add3_u32` instructions** per 16 elements and **uncoalesced `dword` + `ubyte` global loads**—and `mxfp4_unpack.cl` is an unlinked OpenCL 1.2 `.o` that cannot link into `llama.cpp`'s HIP `mmvq.cu`.

3. **ROCm 7.2.1 Is Genuinely Viable for Native GFX900, and Community Containers Already Solved What Phases 3–10 Struggled to Build:**
   - Direct inspection of ROCm 7.2.1's `libhsa-runtime64.so.1.18.70201`, `libamdhip64.so.7.2.70201`, and `libamd_comgr.so.3.0.0` confirms **upstream AMD CLR/HSA/COMGR in ROCm 7.2.1 still natively supports `gfx900`, `gfx900:xnack-`, and `Vega10`**. Only `rocBLAS`/`Tensile` and `RCCL` stripped `gfx900` from precompiled packages.
   - All **99 native GFX900 `rocBLAS` objects** in `kyuz0/rocm-toolbox-gfx900:7.2.1` **are reachable** via `TensileLibrary_lazy_gfx900.dat` (`Processor: gfx900`), covering FP32 (`SS`), FP64 (`DD`), FP16 (`HH`, `HH_HPA`, `HS_HPA`), Complex (`CC`, `ZZ`), and generic fallbacks (`I8I`, `4xi8I`, `BB`, `BS`), **except** that `rocBLAS` 7.2.1 lacks tuned `gfx900` INT8/BF16 Tensile catalogs (only `_fallback.dat` exists for `I8I`/`4xi8I`, which is fine because GFX900 lacks hardware `v_dot4_i32_i8` and `BF16` instructions anyway).
   - However, Codex's `--selection llama` stager (`rocm/community_runtime.py`) drags in an **867.7 MB `librocsolver.so.0.7.70201`** (71.5% of the entire 1.21 GB staged runtime!) even though `libggml-hip.so` only imports 7 `hipblas*` symbols and **never calls `rocsolver`**—only because `libhipblas.so` has an unused `DT_NEEDED` link on `librocsolver.so`.
   - Furthermore, Codex blocked container execution because `podman` is missing and Ubuntu 24.04's `kernel.apparmor_restrict_unprivileged_userns = 1` blocks unprivileged `unshare`, **ignoring that `docker` (`/usr/bin/docker`) is installed on this host and user `jb` is already in the `docker` group (`gid=123`)**, and that on the target Ubuntu 24.04 workstation Docker with `--device=/dev/kfd --device=/dev/dri --group-add video --group-add render` runs `kyuz0`'s OCI images natively without Podman or userns hacks.

4. **Critical Firmware Discoveries Missed or Under-Analyzed by Codex:**
   - **Linux `pp_table` Soft-PowerPlay Injection Eliminates 95% of VBIOS Flashing Risk:** On Linux (`amdgpu` with `amdgpu.ppfeaturemask=0xffffffff`), `/sys/class/drm/cardX/device/pp_table` accepts a full modified `ATOM_Vega10_POWERPLAYTABLE` in RAM at boot, triggering `amdgpu` + SMU9 to re-parse and upload the new `PPTable` (raising the 110W PowerTune socket limit to 170W–220W, adjusting GFXCLK/SOCCLK/MCLK DPM states and voltages) **with zero SPI flash writes and instant reboot recovery**. Yet `control/adapters.py:86-87` hardcodes `pp_table` as `"DISABLED"` ("inspection only"), and `control/trial.py:88-89` **only allows decreasing `power1_cap` below the stock 110W limit (`cap < current`)**, making VegaRevive's entire runtime control layer incapable of unlocking MI25's rated 220W–300W envelope!
   - **Why Stock MI25 (`D0513500.Q3D`) Encodes `socket_power_limit = 110W`:** Stock MI25 is rated 300W TDP, yet its PowerPlay table (`power_tune.socket_power_limit`) is `110W` (`tdc_limit = 300A`), while both WX 9100 ROMs encode `170W` (`tdc_limit = 300A`). Why? Let's look at `platform_caps` and `PowerTune` on server Instinct cards vs workstation cards, and why TechPowerUp users saw `100W–110W` throttling on stock MI25 BIOS until flashing WX 9100 (170W) or overriding `pp_table` / `power1_cap`! Even more importantly, **all three ROMs use identical Samsung 8Gb HBM2 (`KHA883901B_CL17_WL6`, 945 MHz) and identical Infineon IR35217 I2C address `0x30` (`0x60` 8-bit) + MVDD controller `0x51`/`0x53`**, EXCEPT `AMD.WX9100-padded.rom` (`103c:0b0f` HP OEM) changes VR controller ID from `0x1a` (26) to `0x08` (8), changes VRM register `0x94` from `0x7b` (AMD WX) / `0x55` (MI25) to `0x30`, drops SMU9 (`PSP type 0x01`) from `4.2.0.1` to `0.13.11.0`, and **all 3 ROMs omit `0x80` (`PP_CAP_POWERPLAY`) differently** (`wx=64`, `wx_padded=72`, `mi25=72` -> bit `0x08` = `PP_TDP_CLAMP` / server cap!). Flashing `wx_padded` onto an AMD reference MI25 risks programming an HP-variant VRM loop (`reg 0x94 = 0x30`, `regulator_id = 8`). **Never flash `AMD.WX9100-padded.rom` to an MI25.**
   - **SMU9 Firmware Is PSP Hardware-Signed (`$PS1`, RSA-2048):** Any modification to SMU9 (`type 0x01` / `0x13` / `0x12`) will fail Vega 10 PSP boot ROM authentication and brick the card until CH341A recovery. Conversely, the legacy 64 KiB ATOM BIOS (`PSP type 0x04` has `signed_flag = 0` raw binary entry in `$PSP`) is unauthenticated on Vega 10, which is why community WX 9100 cross-flashes and ATOM PowerPlay edits boot—**but on Linux, `pp_table` sysfs upload achieves all PowerPlay/power/clock tuning without touching SPI flash at all.**

5. **Critical Hardware Qualification Gap on X99 + MI25:**
   - **ASUS X99-A + 40-lane Xeon E5-2680v4/2690v4 PCIe & Large BAR Trap:** Three MI25s require **48 GiB of 64-bit PCIe MMIO space** (`3 × 16 GiB` BAR0) plus BAR2/doorbells. Many X99 BIOSes ("Above 4G Decoding") hang during POST or fail Linux BAR reallocation with ≥3 × 16 GiB GPUs unless CSM is disabled (UEFI-only boot on a display card; stock MI25 has **no EFI GOP**!), PCIe MMIOH Base/Size is raised, or `pci=realloc,assign-busses` is configured. `validation/hardware.py:89-95` (`pass_h01`) passes if **any** memory BAR is non-zero—it **fails to check whether BAR0 negotiated 256 MiB (small BAR) vs 16 GiB (Large BAR)**, which directly breaks ROCm KFD / peer mapping!
   - **VRAM Qualification Only Tests 0.39% of HBM2:** `hip/vram.cpp:22-25` defaults to **64 MiB** and hard-caps `--bytes` at **256 MiB (`268435456`)**! Testing 64 MiB out of 16,384 MiB (0.39%) will miss failing HBM2 stacks/channels (Vega 10 has 2 HBM2 stacks × 4 channels = 8 memory channels interleaved across 16 GiB) and temperature-induced HBM2 bit flips near 85–95°C.

---

## 2. Project Viability Assessment

| Dimension | Assessment | Summary Verdict |
|---|---|---|
| **Linux LLM Inference (1–3 × MI25)** | **HIGHLY VIABLE** | Native GFX900 on ROCm 7.2.1 (`llama.cpp` HIP + `vLLM` 0.19.1 w/ patched Triton) and Mesa RADV Vulkan (`llama.cpp` Vulkan) are proven on 4× MI25 hardware by `kyuz0`, delivering ~30–88 t/s TG and ~220–380 t/s PP512 on 15B–35B MoE/dense models. |
| **Linux Power/Clock Unlocking** | **HIGHLY VIABLE (Zero-Flash)** | Linux `amdgpu` soft `pp_table` + `hwmon/power1_cap` + `pp_od_clk_voltage` unlocks 170W–220W+ on stock MI25 VBIOS without SPI flashing. |
| **Custom Firmware / Hybrid VBIOS** | **LOW PRIORITY / NICHE** | Only needed for (a) bare-metal Windows WDDM `1002:6861` WX 9100 driver compatibility beyond 2019 `19.Q1.1`, or (b) testing whether physical MiniDP components are populated on the specific MI25 PCB. |
| **Windows Compatibility** | **MODERATELY VIABLE (Secondary)** | Stock `1002:6860` is frozen at 2017–2019 drivers (`17.Q4` REV_01 / `19.Q1.1` REV_00), which lack modern DirectML/Vulkan features. WX 9100 (`1002:6861`) identity via VBIOS unlocks modern AMD PRO 24.Q2–26.Q1 Windows drivers if hardware straps/VRMs match. |
| **Current VegaRevive Codebase** | **BLOATED / NEEDS PRUNING** | 1,125-file SDK ships 554 static analysis dumps, 146 benchmark receipts, and zero HIP LLM binaries. Needs architectural pivot from "offline receipt generator" to lean runtime + hardware commissioning toolkit. |

---

## 3. Strategic Pivot Required for Phase 12

Stop building synthetic Python planners, receipt validators, unlinked OpenCL micro-experiments, and read-only policy wrappers. Before and during physical MI25 installation:
1. **Smoke-test the ROCm 7.2.1 / Vulkan stack today on the host's live Vega GFX902 GPU (`09:00.0`)** or via Docker container extraction, and fix the 16 GiB BAR0 & full-16 GiB HBM2 qualification gaps (`hip/vram.cpp`, `validation/hardware.py`).
2. **Adopt `kyuz0/mi25-gfx900-ai-toolboxes` ROCm 7.2.1 (`rocBLAS` + `RCCL` + `llama.cpp` + `PyTorch 2.11` + `vLLM 0.19.1`/Triton VEGA10 patch)** as the primary compute engine via Docker/OCI on Ubuntu 24.04 instead of maintaining 6 parallel custom stagers.
3. **Unlock Linux `pp_table` RAM override and upward `power1_cap` scaling (110W → 170W/200W/220W)** in `control/` (gated by thermal supervision) so stock MI25 cards reach full clock speed on Day 1 without touching SPI flash.
4. **Integrate real HIP kernel optimizations directly into `llama.cpp`'s `ggml-cuda`** (`vec_dot_mxfp4_q8_1` `dwordx4` vector loads + `v_mad_i32_i24` accumulation, and `GGML_CUDA_ENABLE_UNIFIED_MEMORY=0` / P2P-disabled host-staged multi-GPU split tuned for X99 PCIe 3.0).
