# 02 — Repository, SDK, Test Suite & Architecture Audit

## 1. Authoritative Repository State

- **Repository:** `/srv/host/apps/rea/VegaRevive` (`https://github.com/joryb/VegaRevive`)
- **Active Development Branch:** `phase-11` at commit `4fad3773bae3d9cc7c74a01a5a8fe238921e8eeb` (receipt-only commit on top of implementation commit `cfd265d9df0e55f79cafa6bf61c67e3cf5a20f22`).
- **Default Branch (`main`):** Intentionally frozen at Phase 2 baseline; never merged with `phase-3` through `phase-11`.
- **Hosted CI Verification (Independently Confirmed via GitHub API):**
  - `cfd265d9df0e55f79cafa6bf61c67e3cf5a20f22`: Run `48166724153` (`linux-offline`, `windows-compute`: `success`) and Run `48166724152` (`original-package-catalog`: `success`).
  - `4fad3773bae3d9cc7c74a01a5a8fe238921e8eeb`: Run `48167356747` (`VegaRevive compute verification`: `success`) and Run `48167356724` (`Phase9 original MI25 REV00 catalog verification`: `success`).
- **Workspace Disk Footprint Warning (`/srv/host` at 90% full, `/` at 93% full):**
  `/srv/host/apps/rea/` consumes **32+ GiB** across 9 historical phase scratch directories (`vegarevive-phase4.LNbGYP` = 7.8 GiB, `vegarevive-phase10` = 6.0 GiB, `vegarevive-phase9` = 5.5 GiB, `vegarevive-phase6` = 4.3 GiB, `tools` = 4.1 GiB, `vegarevive-phase11` = 1.7 GiB, `vegarevive-phase5.l34WZM` = 1.6 GiB), leaving only **6.4 GiB free on `/srv/host`** and **4.0 GiB free on `/`**, while `/tmp/vegarevive-phase11-runtime` holds **12.8 GiB** of OCI layer tarballs on `/`! Any reboot or `/tmp` cleanup wipes the ROCm 6.4.4/7.2.1 cache, and another phase directory will exhaust disk space.

### Codebase Size Breakdown (`phase-11`)

| Directory | Files | Executable Code Lines | JSON / Markdown / Data Lines | Audit Classification |
|---|---:|---:|---:|---|
| `firmware/` | 626 | 4,598 | **363,284** | Core parsers (`rom.py`, `powerplay.py`, `smu9.py`, `variants.py`) are high value; 554 files under `firmware/analysis/` (363k lines of Ghidra `.c` dumps and duplicate JSONs) are repository bloat. |
| `tests/` | 114 | 6,928 | 0 | 426 `unittest` cases; 31.9% test filesystem/symlink/tar/JSON/receipt guardrails rather than GPU/firmware behavior. |
| `control/` | 49 | 3,052 | 168 | Premature abstraction: 25 modules (`autotune.py`, `optimizer.py`, `simulation.py`, `reservations.py`, `schedule.py`) built before any GPU exists, yet incapable of raising `power1_cap` or writing `pp_table`. |
| `rocm/` | 32 | 2,687 | 1,282 | 5 overlapping environment stagers (`lab.py`, `hip_devel.py`, `torch_lab.py`, `community.py`, `community_runtime.py`). |
| `inference/` | 71 | 1,990 | 18,434 | Useful build scripts (`build-llama-hip.sh`, `build-llama-vulkan.sh`), wrapped in excessive lock/manifest layers. |
| `validation/` | 20 | 1,714 | 0 | Strong safety discipline, but misses 16 GiB BAR0 check and relies on 64 MiB VRAM check. |
| `windows/` + `drivers/` | 46 | 2,230 | 3,310 | Solid INF `TargetOSVersion` + SignTool catalog verification + DXGI/DirectML C++ probe (`windows/compute/probe.cpp`). |
| `compute/` | 24 | 1,284 | 0 | Pure Python/NumPy CPU simulation (`h3_operators.py`, `convrot.py`, `pipeline.py`, `quantized.py`)—zero GPU kernels. |
| `hip/` + `kernels/` | 28 | 1,586 | 0 | Only **1,586 LOC** of actual C++/HIP/OpenCL/GLSL GPU code in the entire repository! |
| `benchmarks/` | 146 | 444 | 21,829 | 10 phases of committed status/receipt JSONs (`phase2`..`phase11`) plus Phase 11 `community.py` importer. |
| `docs/` | 84 | 0 | 10,455 | Fragmented across 84 phase-by-phase reports with contradictory historical statements. |
| `dashboard/` + `video-generation/` + `sdk/` + `scripts/` | 49 | 2,159 | 13 | Loopback HTTP viewer, CPU NumPy video timeline mocks, custom tarball bundler, 11 stacked `verify-phase*.sh` scripts. |

---

## 2. Audit of the 1,125-Member SDK (`VegaRevive-SDK-0.11.0-dev-cfd265d.tar.gz`)

**Handoff Question #6:** *Is the 1,125-member SDK unnecessarily complex or redundant?*  
**Answer: YES—severely.**

We inspected every member of `/srv/host/apps/rea/vegarevive-phase11/VegaRevive-SDK-0.11.0-dev-cfd265d.tar.gz` (`23,915,652` compressed bytes, `79,305,050` uncompressed bytes across `1,125` manifest files + `SDK-MANIFEST.json`):

1. **49.2% of All Files by Count (554 of 1,125) Are Static Firmware Analysis Dumps (`firmware/analysis/`, 11.67 MiB uncompressed):**
   - Includes **425 Ghidra decompiled `.c` files** under `firmware/analysis/rea-wx9100/uefi/` (`824 KiB`) and duplicate multi-megabyte JSONs (`firmware/analysis/phase2/wx9100-vs-mi25.json` = 2.20 MiB AND `firmware/analysis/wx9100-vs-mi25.json` = 2.11 MiB; `phase2/wx9100.json` = 1.19 MiB AND `wx9100.json` = 0.63 MiB). None of these 554 files are needed on a target GPU host!
2. **248 JSON Files (13.00 MiB uncompressed) Ship Inside the SDK:**
   - Includes 146 historical `benchmarks/phase2..phase11/*.json` receipts and `inference/comfy/upstream-lock.json` (`856 KiB`). They ship solely so `scripts/verify-phase2.sh` through `verify-phase11.sh` can pass inside an extracted SDK!
3. **Only Vulkan `llama.cpp` Ships in `bin/llama/`—Native HIP `llama.cpp` Is Excluded:**
   - `bin/llama/` (`59.48 MiB` uncompressed, 75% of uncompressed SDK bytes) contains **only** the Phase 2/8/10 Vulkan/CPU `llama.cpp` build (`libggml-vulkan.so.1` = 31.35 MiB, commit `7d58ebd9`).
   - The native GFX900 HIP `llama.cpp` build (`llama-hip-gfx900-7d58ebd.tar.gz`, 76.7 MiB) and the staged ROCm 7.2.1 runtime are **not** in the SDK, and the only native HIP binaries inside the SDK are two tiny diagnostic micro-binaries: `bin/gfx900-ops` (56 KiB) and `bin/gfx900-vram` (41 KiB).
4. **Rebuilding vs Reusing Artifacts (`sdk/bundle.py`):**
   - Because Phase 10's Vulkan build tree was deleted to save disk space, `sdk/bundle.py` copies `bin/llama/*` out of the Phase 10 SDK tarball (`VegaRevive-SDK-0.10.0-dev-d02bf11.tar.gz`) with 10 unit tests (`tests/test_phase11_sdk.py`) dedicated to validating tarball-to-tarball copy provenance. Standard OCI/Docker images or GitHub Release artifacts per component would eliminate `sdk/bundle.py` entirely.

---

## 3. Audit of Test Suite Coverage & Honesty (`426` Tests)

**Handoff Question #7:** *Does test coverage accurately represent real functionality?*  
**Answer: The tests are honest about their labels, but the 426 test count vastly overstates GPU/runtime readiness.**

### Reproduction Step
```bash
cd /srv/host/apps/rea/VegaRevive
TMPDIR=/tmp python3 -m unittest discover -s tests
# Ran 426 tests in 19.036s — OK (skipped=14)
# (With VEGAREVIVE_WX_ROM=/srv/host/apps/rea/AMD.WX9100.16384.180922.rom and EFI PYTHONPATH: 413 passed, 13 skipped)
```

### Quantitative Classification of All 426 Test Methods (`tests/test_*.py`)

| Category | Test Count | Share | What Actually Executes |
|---|---:|---:|---|
| **Filesystem / Symlink / FIFO / Tar / UID / JSON Guardrails** | 107 | **25.1%** | Forged PAX headers, sparse tar rejection, `O_NOFOLLOW` symlink rejection, `0700` dir modes, duplicate JSON keys, `NaN`/`Inf` rejection, CRLF byte preservation, process stdout flood truncation at 4 MiB. |
| **Receipt / Ledger / Schema / Doc Self-Consistency** | 29 | **6.8%** | Verifies that `benchmarks/phase*/STATUS.json`, `docs/phase*-tasks.json`, `PROGRESS.md`, and SHA-256 pointers agree with committed static files (`scripts/validate-phase6.py`..`validate-phase11.py`). |
| **CPU / NumPy / Synthetic Control & Topology Planners** | 119 | **27.9%** | Runs pure-Python/NumPy math (`compute/h3_operators.py`, `convrot.py`, `video-generation/operators.py`), synthetic sysfs trees in `/tmp` (`test_phase9_controls.py`, `test_phase3_cooling.py`), and synthetic multi-GPU placement dicts. |
| **Firmware / ATOM / PowerPlay / SMU / GOP Static Analysis** | 80 | **18.8%** | Real byte-level parsing, reversible PowerPlay diffing, C ABI struct layout probes, three-ROM comparison, and Ghidra receipt hash checks. **High engineering value.** |
| **Runtime ELF / CCOB / Loader / OCI / SDK Packaging** | 68 | **16.0%** | Real ELF header / AMDGPU `e_flags` (`0x12c` = `gfx900`) checks, Zstandard `CCOB` decompression, `ld.so --list` dependency closure, and SDK byte-reproducibility. |
| **Windows INF / SetupAPI / Catalog / WARP Fixtures** | 23 | **5.4%** | Real INF `TargetOSVersion` precedence, SetupAPI log parsing, PowerShell mock CIM smoke; Windows CI runs D3D12/DirectML against Microsoft WARP (CPU software rasterizer) and SignTool catalog verification. |

### Specific Findings Against the 18 Audit Checkpoints

1. **False positives / CPU fallback disguised as GPU acceleration?** **NONE FOUND.** Codex consistently tags CPU/NumPy/WARP outputs with `"hardware_execution": "NOT_RUN"` or `"adapter_type": "software_warp"` (`windows/compute/probe.cpp`, `compute/operators.py`, `benchmarks/community.py:68`).
2. **Stacked Verification Redundancy (`scripts/verify-phase11.sh`):**
   `scripts/verify-phase11.sh:5` calls `bash scripts/verify-phase10.sh`, which calls `verify-phase9.sh` -> `verify-phase8.sh` -> `verify-phase7.sh` -> `verify-phase6.sh` -> `verify-phase5b.sh` -> `verify-phase5.sh` -> `verify-phase4.sh` -> `verify-phase3.sh` -> `verify-phase2.sh`! The full `unittest discover` runs first (`426` tests), and then phases 5B through 11 **re-run their own subsets a second time** (`18 + 48 + 31 + 23 + 60 + 44 + 101 = 325` duplicate test executions per CI run, visible in `benchmarks/phase11/sdk.json:63-104`).
3. **Missed Live Vega GPU on the Development Host (`09:00.0`):**
   `lspci -nn -s 09:00.0` and `/sys/class/kfd/kfd/topology/nodes/1/properties` show this Ubuntu 24.04.5 host (`solperpa.com`, kernel `7.0.0-44-generic`) has an **active AMD Raven Ridge Vega GPU (`1002:15dd`, `gfx_target_version 90002` = `gfx902`, 11 CUs / 44 SIMDs, 64 KiB LDS, `/dev/kfd` + `/dev/dri/renderD128`)**!
   - `gfx902` shares **100% of the Vega 10 (`gfx900`) scalar/vector ISA** (including `v_perm_b32`, `v_mul_i32_i24_sdwa`, `v_pk_fma_f16`, `ds_bpermute_b32`, 64 KiB LDS, and lack of `v_dot4_i32_i8`).
   - While `validation/stock.py` rightly restricts MI25 board qualification to `1002:6860`, Codex could have tested `mxfp4_unpack`, `gfx900_ops`, Mesa RADV Vulkan `llama.cpp`, and Triton's `VEGA10` (`GK_GFX900` / `GK_GFX902`!) patch on real Vega silicon right on this machine (after adding user `jb` to `render`/`video` or via Docker).

---

## 4. Concrete Code Defects & Architectural Flaws

| ID | Location | Defect / Architectural Flaw | Impact |
|---|---|---|---|
| **REPO-01** | `control/trial.py:88-89`, `control/adapters.py:143-145` | `not max(minimum, limits[0]) <= cap < current <= min(maximum, limits[1])` **forbids raising `power1_cap` above the boot default (`cap < current`)**! Stock MI25 boots at `110W` (`110000000` uW); raising to 170W–220W is unconditionally rejected as a `ControlError`. | Blocks unlocking MI25 compute performance on stock firmware. |
| **REPO-02** | `control/adapters.py:86-87, 117-118`, `control/sysfs.py:138` | `pp_table` is hardcoded `"DISABLED"` and `sysfs.py:138` refuses even to read its binary bytes (`None if name == "pp_table"`). | Completely misses Linux's zero-flash RAM PowerPlay table override (`/sys/class/drm/cardX/device/pp_table`). |
| **REPO-03** | `validation/hardware.py:89-95` (`pass_h01`) | `any(r["bytes"] and r["start"] and r["flags"] & 0x200 for r in report["resources"][:6])` passes if BAR0 is `256 MiB` (`0x10000000`) instead of `16 GiB` (`0x400000000`). | Fails to catch missing Above 4G Decoding / Resizable/Large BAR on X99, which breaks ROCm KFD aperture mapping on MI25. |
| **REPO-04** | `hip/vram.cpp:22-25`, `validation/platform.py:64` | `hip/vram.cpp` defaults to `64 MiB` and rejects `--bytes > 268435456` (`256 MiB`) with `Usage: --bytes 1048576..268435456`. | Leaves **98.4%–99.6% of each 16 GiB HBM2 stack untested** during Stock commissioning. |
| **REPO-05** | `rocm/community_runtime.py` (`--selection llama`) | Stages `librocsolver.so.0.7.70201` (`867,725,784` bytes = **827.5 MiB**) and `libhipblaslt.so` (`8.75 MiB`) into every `llama` runtime view, bloating a ~340 MB runtime to **1.21 GB**. | Wastes scarce disk space (`6.4 GiB` left on `/srv/host`) for unused LAPACK solvers. |
| **REPO-06** | `rocm/community.py` | Hardcodes rootless `podman` as the only OCI container runner and marks container execution `BLOCKED` when `/usr/bin/docker` is installed and `jb` is in group `docker`. | Prevents running `kyuz0` `llama.cpp`, `PyTorch`, `vLLM`, and `ComfyUI` containers on Ubuntu 24.04. |
| **REPO-07** | `validation/platform.py:50` | `topology_ready = (len(devices) == 3 and sorted(d.get('link_width') or 0 for d in devices) == [8, 16, 16])` hardcodes exact `[8, 16, 16]` widths; if X99 bifurcates `[8, 8, 16]` (e.g., 28-lane Xeon or M.2/NVMe lane sharing on ASUS X99-A), `topology_ready` is permanently `BLOCKED`. | False commissioning block on valid X99 lane topologies (ASUS X99-A shares `PCIEX16_3` x8 bandwidth with M.2/USB3.1!). |
| **REPO-08** | `compute/h3_operators.py`, `compute/convrot.py`, `video-generation/*` | Pure Python/NumPy CPU implementations of MiniMax H3 state-space operators and synthetic video frame budgeters with zero HIP/Triton/PyTorch GPU execution path. | Dead-end CPU simulation code masquerading as AI/video infrastructure. |
