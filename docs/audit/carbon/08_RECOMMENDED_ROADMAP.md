# 08 — Recommended Prioritized Engineering Roadmap (Phase 12+)

Recommendations are ranked strictly by safety, hardware readiness, and measurable inference throughput impact (`P0` → `P4`).

---

## P0 — Critical Correctness & Safety Issues

### P0-01: Retire `AMD.WX9100-padded.rom` as a Flash/Hybrid Candidate
- **Problem:** `AMD.WX9100-padded.rom` (`103c:0b0f` HP OEM `D05103`) changes `VoltageObject_Info` `regulator_id` from `26` (AMD `D05101`/`D05135` IR35217) to `8`, alters IR35217 loop register `0x94` to `0x30`, downgrades SMU9 from `4.2.0.1` to `0.13.11.0`, downgrades UMC ucode (`12969618`), and lowers max DCEFCLK (`800 MHz`).
- **Supporting Evidence:** `docs/audit/carbon/03_FIRMWARE_AUDIT.md` (Section 2, Discovery 1); `firmware/analysis/phase11/comparison-receipt.json`; raw hex at `0x99a2` and `0x2d000`.
- **Proposed Solution:** Mark `AMD.WX9100-padded.rom` permanently `REJECTED_FOR_FLASH` in `firmware/branches/catalog.json` and `firmware/variants.py`, retaining it solely as read-only parser test data.
- **Expected Benefit:** Prevents misconfiguring VRM telemetry/OCP or flashing downgraded SMU9 firmware onto AMD MI25 boards.
- **Risks:** None (read-only policy).
- **Dependencies:** None.
- **Validation Procedure:** Unit test asserting `firmware.variants` rejects `103c:0b0f` as a transplant donor for `1002:0c35`.
- **Relative Effort:** XS (< 1 hour).

### P0-02: Enforce Multimeter Power Pinout Check, Single-PSU Topology Preference & 16 GiB BAR0 Gate
- **Problem:** (a) `validation/hardware.py:89-95` (`pass_h01`) passes a broken `256 MiB` small BAR0 (`CSM=Enabled` / `Above 4G=Disabled`); (b) `FIRST_BOOT_RUNBOOK.md` lacks a mandatory 12V/GND pinout verification step (preventing EPS12V vs PCIe 8-pin mixups) and dual-PSU slot-vs-8pin split prohibition; (c) `hip/vram.cpp:22-25` tests only `64–256 MiB` (0.39–1.56%) of 16 GiB HBM2.
- **Supporting Evidence:** `validation/hardware.py:89-95`, `hip/vram.cpp:22-25`, `docs/PHASE11_DEPLOYMENT.md:102-105`.
- **Proposed Solution:**
  1. Require `BAR0 >= 16 GiB` (`mem_info_vis_vram_total == mem_info_vram_total`) in `pass_h01` with clear X99 BIOS remediation output (`Above 4G Decoding = Enabled`, `CSM = Disabled` w/ GOP helper card or headless boot).
  2. Upgrade `hip/vram.cpp` to test up to **95% of free HBM2 (`~15 GiB`)** using an on-GPU verification reduction kernel + UMC RAS/ECC error delta check, plus PCIe `max_link_speed` / AER error checks (`aer_dev_nonfatal == 0`).
  3. Require single-PSU (`EVGA 1300W` handles all 3 × MI25 up to ~215W/card) or isolated whole-riser+card per PSU, never splitting slot 12V and aux 12V across two PSUs.
- **Expected Benefit:** Catches defective HBM2 stacks, PCIe riser errors, and X99 BAR truncation *before* silent LLM corruption or hardware damage.
- **Risks:** Large VRAM allocation triggers OOM if another GPU process is active (mitigated via `hipMemGetInfo`).
- **Dependencies:** ROCm compiler (`clang++` already cached on host) to recompile `bin/gfx900-vram`.
- **Validation Procedure:** Offline unit tests on BAR0/AER parsers + GPU smoke test on host `09:00.0` (`gfx902`) + physical MI25 Stock gate.
- **Relative Effort:** S (0.5–1 day).

### P0-03: Reclaim Workspace Disk Space & Relocate `/tmp` 12.8 GiB Runtime Cache
- **Problem:** `/` is `93%` full (`4.0 GiB` free, holding `12.8 GiB` in `/tmp/vegarevive-phase11-runtime`) and `/srv/host` is `90%` full (`6.4 GiB` free, holding `25+ GiB` in obsolete `vegarevive-phase4..10` scratch dirs).
- **Supporting Evidence:** `df -h`, `du -sh /srv/host/apps/rea/*` (`02_REPOSITORY_AUDIT.md`).
- **Proposed Solution:** Verify archive digests, prune redundant unpacked build trees from `vegarevive-phase4..10` (retaining final `.tar.gz` SDKs and JSON receipts), and move `/tmp/vegarevive-phase11-runtime` to persistent storage outside `/`.
- **Expected Benefit:** Frees ~20+ GiB on `/srv/host` and `12.8 GiB` on `/`, preventing ENOSPC failures and reboot cache loss.
- **Risks:** Deleting an unarchived intermediate file if not checked first (verify SHA-256 receipts before removal).
- **Dependencies:** Operator approval for cleanup outside git.
- **Validation Procedure:** `df -h` > 25% free + `bash scripts/verify-phase11.sh` PASS.
- **Relative Effort:** XS (1 hour).

---

## P1 — Major Functionality Blockers (High-Impact Pre-Hardware & Day-1 Work)

### P1-01: Implement Linux Soft-PowerPlay (`pp_table` RAM Override) & Upward `power1_cap` Scaling
- **Problem:** Stock MI25 VBIOS throttles at **`110 W` SVI2 socket power** and forces `1100 mV` SoC voltage at 945 MHz HBM2, yet `control/adapters.py:86-87` disables `pp_table` and `control/trial.py:88-89` forbids raising `power1_cap` above the current 110W value (`cap < current`)!
- **Supporting Evidence:** `03_FIRMWARE_AUDIT.md` (Discovery 3 & Section 3); `control/trial.py:88-89`; `control/adapters.py:86-87,143-145`.
- **Proposed Solution:**
  1. Add `firmware.powerplay_edit` profile generator producing verified 661-byte MI25 `pp_table` blobs (`150W`, `170W`, `200W`, `220W` `socket_power_limit`, `soc_voltage_index = 3` @ 945 MHz HBM2, WX 9100 GFXCLK states `0..6`, preserving MI25 `vr_soc_limit=111` and `fan_parameters=128`).
  2. Add guarded root-admitted `pp_table` sysfs upload + upward `power1_cap` support in `control/trial.py` (strictly requiring active `control/thermal.py` supervision with `HBM <= 80°C`, `edge <= 80°C`, `junction <= 95°C`, and external fan RPM >= threshold, with automatic rollback to original cached `pp_table` bytes on exit/fault).
- **Expected Benefit:** **+50% to +90% sustained compute/LLM clock speed on Linux on Day 1 with ZERO SPI VBIOS flashing risk!**
- **Risks:** Excess VRM/PSU draw if cooling fails (mitigated by mandatory 250 ms thermal/tachometer watchdog + step-by-step `110W → 150W → 170W → 200W` admission).
- **Dependencies:** `amdgpu.ppfeaturemask=0xffffffff` kernel boot parameter; P0-02 thermal sensor split.
- **Validation Procedure:** Verify byte-exact 661-byte `pp_table` roundtrip in `firmware/powerplay.py` + attended `thermal_10s`/`thermal_60s`/`thermal_30m` GEMM stability at each watt step.
- **Relative Effort:** M (1–2 days).

### P1-02: Enable Docker OCI Execution & Clean-Room ROCm 7.2.1 (`llama.cpp` + `vLLM` + `PyTorch`) Buildfiles
- **Problem:** `rocm/community.py` blocks container execution because rootless `podman` is unavailable on Ubuntu 24.04 (`apparmor_restrict_unprivileged_userns=1`), ignoring `/usr/bin/docker`, while `rocm/community_runtime.py` copies an unused 867 MB `librocsolver.so` and lacks license/source-to-image proof for `kyuz0`'s Hub images.
- **Supporting Evidence:** `04_RUNTIME_AUDIT.md`, `06_COMMUNITY_COMPARISON.md`, `rocm/community.py`, `deployment.json`.
- **Proposed Solution:**
  1. Add Docker Engine execution support (`docker run --device=/dev/kfd --device=/dev/dri/renderD12X --security-opt=no-new-privileges`) to `rocm/community.py`.
  2. Commit clean-room, commit-SHA-pinned `containers/Dockerfile.rocm721-gfx900`, `Dockerfile.llama-rocm721`, and `Dockerfile.vllm-rocm721` (incorporating the 3-file Triton `ISAFamily::VEGA10` patch + `vLLM` `BLOCK_M=64` 64 KiB LDS fix + `flash-attention` `BLOCK_N=16`).
  3. Rebuild Vulkan `llama.cpp` at the **exact same commit (`c08d28d0`)** as ROCm 7.2.1 `llama.cpp` for un-confounded A/B benchmarks, and run an immediate pre-MI25 GPU execution smoke test on this host's live `09:00.0` Vega `gfx902` APU!
- **Expected Benefit:** Full native ROCm 7.2.1 `llama.cpp`, `PyTorch 2.11`, `vLLM 0.19.1`, and `ComfyUI` ready to run the moment MI25 cards boot, with 100% source-to-binary provenance and Apache/MIT license compliance.
- **Risks:** Docker group carries host-equivalent privileges (mitigate with explicit argv, `--cap-drop=ALL`, read-only model mounts, no network during benchmarks).
- **Dependencies:** P0-03 disk space.
- **Validation Procedure:** Live GPU kernel & tiny-LLM numerical equivalence test (CPU vs Vulkan RADV vs ROCm 7.2.1 HIP) on host `09:00.0` (`gfx902`), followed by MI25-A/B/C execution.
- **Relative Effort:** M (2 days).

---

## P2 — Significant Performance & Multi-GPU Optimizations

### P2-01: Real `llama.cpp` GFX900 HIP Kernel Patch (`v_pk_fma_f16` / `v_mad_i32_i24` + Aligned `dwordx4` MXFP4 Loads)
- **Problem:** Codex's `kernels/mxfp4_unpack.h` is an unlinked OpenCL `.o` that increases VALU ops by `+31%`, whereas `llama.cpp`'s real `gfx900` bottleneck in `mmvq.cu` is 24 `v_mul_i32_i24_sdwa`+`v_add3_u32` ops (due to missing `dp4a`) and unaligned 1-byte/4-byte global loads on 17-byte `block_mxfp4` structs.
- **Supporting Evidence:** `05_PERFORMANCE_STRATEGY.md` (Section 3); `community-mxfp4-mmvq-7.2.1.isa:96-175`; `mxfp4.o` disassembly.
- **Proposed Solution:** Retire `mxfp4_signed_magnitude` and write a real `ggml-cuda` HIP specialization for `__gfx900__`:
  1. Replace separate `v_mul_i32_i24_sdwa` + `v_add3_u32` in `ggml_cuda_dp4a` with fused `v_mad_i32_i24` chains (benefits **all** Q4/Q5/Q6/Q8/MXFP4 GGUF models!).
  2. Prototype a packed-FP16 (`v_pk_fma_f16`, 24.58 TFLOPS) `vec_dot_mxfp4_f16` path + cooperative 4-lane `dwordx4` + `dword` aligned loads for `block_mxfp4`, keeping VGPR count `<= 32` (`0` scratch spills!).
- **Expected Benefit:** Estimated **+15% to +35% token generation (`TG`) and prompt processing (`PP`) throughput** on `GPT-OSS-20B` and quantized GGUF models on MI25.
- **Risks:** FP16 subnormal/overflow edge cases if block scales (`E8M0`) are applied before rather than after intra-block `v_pk_fma_f16` accumulation (keep `v_pk_fma_f16` on unscaled `[-6.0, +6.0]` E2M1 × normalized FP16 tile, then multiply by `E8M0` scale in `fp32`!).
- **Dependencies:** P1-02 (`llama.cpp` ROCm 7.2.1 build environment).
- **Validation Procedure:** Exhaustive per-block max-abs/ULP error check against `fp32` CPU reference + `llvm-readelf --notes` confirming `private_segment_fixed_size == 0` + `llama-bench` PP512/TG128 A/B comparison.
- **Relative Effort:** M–L (2–3 days).

### P2-02: X99-Aware Multi-GPU Orchestration (`-sm layer`, MoE `-ot` Hybrid Offload & `TP=2` + 1 Layout)
- **Problem:** X99 Haswell-E/Broadwell-E lacks fast GPU-to-GPU P2P BAR routing without PLX switches, `validation/platform.py:50` hardcodes `[8, 16, 16]` PCIe widths, and `TP=3` fails on standard `32`/`64`-head LLMs (`32 % 3 != 0`).
- **Supporting Evidence:** `validation/platform.py:50`, `validation/topology.py:67-68`, `05_PERFORMANCE_STRATEGY.md` (Section 4).
- **Proposed Solution:**
  1.Relax `validation/platform.py:50` to admit `[4..16, 8..16, 16]` link widths.
  2. Configure multi-GPU presets around real X99 physics: `--split-mode layer` for 2–3 GPU `llama.cpp`; `-ot ".ffn_.*_exps.=CPU"` expert offloading for `GPT-OSS-120B` across `48 GiB` HBM2 + `128 GB` DDR4; and `TP=2` (`NCCL_P2P_DISABLE=1` auto-tuned vs P2P) + `GPU2` dedicated auxiliary model for `vLLM`.
- **Expected Benefit:** Near-linear memory capacity scaling (`48 GiB`) with `<3%` PCIe 3.0 latency overhead on layer-split decode.
- **Risks:** NUMA cross-socket penalty if dual-socket X99 were used (single-socket ASUS X99-A has 1 NUMA node, simplifying host-staged transfers).
- **Dependencies:** Physical 2–3 card installation.
- **Validation Procedure:** Measure `hip/transfers` (`explicit_host_staging` vs `peer_access_enabled_api`), `hip/rccl_probe`, and 1- vs 2- vs 3-card `llama-bench` scaling.
- **Relative Effort:** S–M (1–2 days).

---

## P3 — Maintainability, SDK & Secondary Platform Improvements

### P3-01: Prune SDK Archive (`1,125 → <150` Members) & Flatten Stacked CI Test Runners
- **Problem:** SDK `0.11.0-dev` bundles 554 static firmware analysis `.c`/`.json` dumps and 146 historical benchmark receipts; `scripts/verify-phase11.sh` re-runs 325 unit tests twice; `compute/h3_operators.py` and `video-generation/` are dead-end CPU NumPy simulations.
- **Supporting Evidence:** `02_REPOSITORY_AUDIT.md` (Sections 2 & 3).
- **Proposed Solution:** Exclude `firmware/analysis/*`, `benchmarks/phase2..10/*`, and `docs/PHASE4..10*` from `sdk/bundle.py`; move CPU-only simulations (`h3_operators.py`, `video-generation/`) to `research/archive/`; replace the 10-deep `verify-phase11.sh → ... → verify-phase2.sh` chain with a single `unittest discover` + phase11 validator.
- **Expected Benefit:** Cuts SDK file count by `>85%`, halves CI runtime, and makes the codebase navigable.
- **Risks:** Existing `test_phase6_sdk.py`/`test_phase11_sdk.py` member-count assertions must be updated intentionally.
- **Dependencies:** None.
- **Validation Procedure:** Clean clone `unittest discover` + `sdk.bundle` stage/verify test.
- **Relative Effort:** S (1 day).

---

## P4 — Experimental Research (Post-Qualification Only)

### P4-01: Minimal Hybrid VBIOS (`UEFI GOP` + Optional `1002:6861` WX 9100 ID Preserving MI25 VRM & PHY Tables)
- **Problem:** Stock MI25 (`1002:6860`) lacks a UEFI GOP driver (requiring CSM or a second GPU to boot X99) and is locked out of post-2019 Windows AMD PRO drivers (`24.Q2`–`26.Q1`). Meanwhile, raw cross-flashing `AMD.WX9100.16384.180922.rom` overwrites MI25's VRM scaling registers (`0x93=0xa0, 0x94=0x55`), `mc_phyinit` (`0x00013600`), `fan_parameters` (`0x80` no-fan), and upper 768 KiB `$PSP` directory.
- **Supporting Evidence:** `03_FIRMWARE_AUDIT.md` (Sections 2 & 3).
- **Proposed Solution:** *Only after full Linux Stock & `pp_table` qualification and 3× verified CH341A backups on a designated test card:* test appending AMD WX 9100's EFI GOP PCI image (`code_type=3`, with GOP `Supported` accepting `1002:6860`) into MI25's unsigned `PSP type 0x04` region (if space below `0x20000` permits: `64,512 + 43,520 = 108,032 <= 131,072` (`0x20000`)—**IT FITS cleanly before `0x20000`!**), and separately evaluate a Windows-only Hybrid VBIOS preserving MI25 `VoltageObject_Info` + `VRAM_Info` + `no-fan` bit.
- **Expected Benefit:** Enables CSM-less UEFI Above-4G boot on X99 and modern Windows 11 DirectML/Vulkan drivers without sacrificing MI25 VRM/HBM2 electrical safety.
- **Risks:** Brick until CH341A recovery if `PSP type 0x04` size field (`0xfc00 → 0x1a600`) or PCI `last_image` bit is malformed.
- **Dependencies:** Full Stock qualification + verified external CH341A recovery + explicit human authorization.
- **Validation Procedure:** Offline parser/integrity check + single-card flash with CH341A on bench + Linux/Windows boot & telemetry verification.
- **Relative Effort:** M (2 days).
