# 06 — Community Solutions & Upstream Comparison

## 1. Direct Comparison: `kyuz0/mi25-gfx900-ai-toolboxes` vs VegaRevive

We audited the complete pinned checkout of `kyuz0/mi25-gfx900-ai-toolboxes` (`0d2927aeaa88b015471d2cb3c6879c17ee30d774` under `/srv/host/apps/rea/vegarevive-phase11/community/`, adapted from `mixa3607/ML-gfx906`) and its published OCI layers.

| Capability | `kyuz0/mi25-gfx900-ai-toolboxes` | VegaRevive (`phase-11`) | Superior Approach & Action |
|---|---|---|---|
| **ROCm 7.2.1 Base (`rocBLAS` + `RCCL`)** | Clean multi-stage `rocm.Dockerfile` rebuilding `ROCm/rocBLAS` (`--architecture gfx900`) and `ROCm/rccl` (`--amdgpu_targets gfx900`) into `.deb`s installed cleanly over `rocm/dev-ubuntu-24.04:7.2.1-complete`. Physically tested on 4 × MI25. | Custom Python selective tar extractor (`rocm/community_runtime.py`) copying 194 files (1.21 GB, including 867 MB unused `librocsolver.so`) from `kyuz0`'s image without executing anything. | **`kyuz0` Dockerfile + Docker OCI runtime wins decisively.** Build `rocm.Dockerfile` from pinned commit SHAs in VegaRevive for full provenance + license clarity. |
| **`llama.cpp` HIP (`gfx900`)** | Built against ROCm 7.2.1 Clang 22 (`c08d28d0`), zero scratch in MXFP4 MMVQ/FA-vec, physically benchmarked (`87.74 t/s` GPT-OSS-20B). | Phase 9/10 `llama-hip-gfx900-7d58ebd.tar.gz` built against experimental TheRock wheels; never run on a GPU. | **Adopt `kyuz0`'s ROCm 7.2.1 build recipe** (drop the no-op `-DGGML_HIP_ROCWMMA_FATTN=ON` flag and pin exact git commit). |
| **PyTorch (`gfx900`)** | Full `torch 2.11.0` + `torchvision` + `torchaudio` built natively on ROCm 7.2.1 (`PYTORCH_ROCM_ARCH=gfx900 USE_FLASH_ATTENTION=OFF USE_MEM_EFF_ATTENTION=OFF`). | Partial `therock-torch-eager` lock (`rocm/torch_lab.py`), currently unconfigured and skipped in tests (`13` skips). | **Adopt `kyuz0`'s `torch.Dockerfile` / wheel** instead of fragile TheRock nightly wheels. |
| **Triton & `vLLM 0.19.1` (`gfx900`)** | **Working `vLLM 0.19.1` on 4 × MI25** (`211–306 t/s` TP=4 serving throughput!) via 3 surgical patches:<br>1. Triton `ISAFamily::VEGA10` (`GK_GFX900`/`GK_GFX902`, `warpSize=64`, direct-to-LDS policy).<br>2. `flash-attention` `BLOCK_N=16, waves_per_eu=1`.<br>3. `vLLM` `prefix_prefill.py` **`BLOCK_M = 128 → 64`** (`81,920 B → ~49 KiB` to fit Vega 10's 64 KiB LDS!). | Only a Phase 4 `kernels/triton_probe.py` stub; **zero `vLLM` implementation**. | **`kyuz0` / `ai-infos` already solved `vLLM` + Triton on MI25.** Port those exact 3 patches (MIT/Apache-2.0 upstream forks) with pinned 40-char commit SHAs. |
| **ComfyUI (`gfx900`)** | Working container with `--lowvram` + Qwen-Image GGUF Q4/Lightning workflows tested on 16 GiB MI25. | 43 files of Python lock/staging wrappers (`inference/comfy/`), tested only weight-free on CPU. | **Use `kyuz0`'s ComfyUI container approach**; retire bespoke wheel-stager complexity. |
| **Firmware RE, PowerPlay, Thermal Watchdog & Windows Native Drivers** | **None** (assumes user already cooled cards and set power/BIOS externally; Fedora-centric `toolbox`). | **Strong original engineering:** 3-ROM byte/semantic parser, reversible PowerPlay editor, SMU9/GOP analysis, thermal/tachometer process watchdog (`control/thermal.py`), and Windows `TargetOSVersion`/SignTool driver verifiers. | **VegaRevive wins here.** Keep and sharpen VegaRevive's firmware, thermal supervision, Linux `pp_table` RAM override, and hardware commissioning tools. |

---

## 2. Ubuntu 24.04 Portability Analysis (`kyuz0` Fedora 43 Host vs Ubuntu 24.04 Target)

1. **Userland Compatibility — 100% Native Ubuntu 24.04 (`noble`):**
   Every `kyuz0` container (`rocm`, `pytorch`, `llama.cpp`, `vllm`, `comfyui`) is built `FROM rocm/dev-ubuntu-24.04:7.2.1-complete` (`Ubuntu 24.04` glibc `2.39`, Python `3.12`)—matching our Ubuntu 24.04 LTS workstation natively!
2. **Why `kyuz0` Warned About `toolbox` on Ubuntu — And the Clean Fix:**
   `kyuz0` uses Red Hat's `toolbox` wrapper on Fedora 43, which relies on rootless Podman user namespaces. On Ubuntu 24.04 LTS, AppArmor sets `kernel.apparmor_restrict_unprivileged_userns = 1` by default (as we observed on `solperpa.com`), breaking unprivileged `toolbox`/`unshare`.
   - **Clean Ubuntu 24.04 Solution:** Run the exact same OCI images directly under **Docker Engine** (`/usr/bin/docker`, already installed on this host!) with explicit device passthrough and **zero host security weakening**:
     ```bash
     docker run --rm -it \
       --device=/dev/kfd \
       --device=/dev/dri/renderD128 \
       --group-add video --group-add render \
       --ipc=host --shm-size=16g \
       -v /srv/models:/models:ro \
       docker.io/kyuz0/llamacpp-toolbox-gfx900:rocm-7.2.1
     ```
   - Notice `--device=/dev/dri/renderD12X` even enforces **strict per-card isolation** at the Linux cgroup device level without trusting `HIP_VISIBLE_DEVICES`!

---

## 3. Evaluation of TechPowerUp Vulkan Thread & Community Claims

- **Reported Results (`GPT-OSS-20B` via Vulkan `llama.cpp`):**
  - Stock MI25 (`~100W` reported sensor, `23/24` layers offloaded): `20.99 t/s` TG.
  - Cross-flashed WX 9100 (`170W` cap, `24/24` layers offloaded): `61.57 t/s` TG (`64 t/s` w/ boost).
- **Engineering Assessment:**
  1. Codex rightly noted that `23/24 → 24/24` layer offload (eliminating CPU round-trip on 1 MoE layer!) and `110W → 170W` PowerTune limit were changed simultaneously, so the `3×` jump is **not** a "magic WX 9100 firmware instruction" effect—it is **100% GPU offload + lifting MI25's 110W PowerTune cap**.
  2. Comparing `61.57–64 t/s` (Vulkan @ 170W) vs `kyuz0`'s `87.74 t/s` (ROCm 7.2.1 HIP @ 220W): **Native ROCm 7.2.1 HIP outperforms Vulkan by ~37% on GPT-OSS-20B**, while Mesa RADV Vulkan remains an excellent zero-ROCm fallback (`>60 t/s`).
  3. Crucially, on Linux we can achieve the exact same `110W → 170W–220W` unlock on **stock MI25 firmware** via `/sys/class/drm/cardX/device/pp_table` without cross-flashing WX 9100!

---

## 4. Licensing & Supply-Chain Boundaries

1. **`kyuz0/mi25-gfx900-ai-toolboxes` Repo License:** Has **no root `LICENSE` file** (all-rights-reserved default on the wrapper shell scripts/Dockerfiles themselves), while the underlying software (`ROCm/rocBLAS`, `ROCm/Tensile`, `ROCm/rccl`, `pytorch`, `llama.cpp`, `triton`, `vllm`, `flash-attention`) is MIT / Apache-2.0 / BSD-3-Clause.
2. **Safe Clean-Room Strategy for VegaRevive:**
   - Do **not** copy `kyuz0`'s shell scripts or redistribute `kyuz0`'s prebuilt Docker Hub layers inside VegaRevive's SDK archive.
   - Instead: (a) allow users to pull `kyuz0` images directly from `docker.io` at runtime via digest-pinned `docker pull`, AND (b) maintain VegaRevive's own clean-room Apache/MIT `containers/Dockerfile.rocm721-gfx900` that builds directly from official `rocm/dev-ubuntu-24.04:7.2.1-complete` + pinned 40-hex upstream commits of `ROCm/rocBLAS`, `ROCm/rccl`, `ggml-org/llama.cpp`, `triton-lang/triton`, and `vllm-project/vllm`. That completely resolves Phase 11's "source-to-image correspondence and license clearance" blocker!
