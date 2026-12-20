# VegaRevive

[2026-12-20 workstation checkpoint · MiniDP, GPU cooling and recovery](firmware/analysis/mi25-cu/kernel/wathai/README.md)

[MI25 driver trials, findings, measurements and recovery](firmware/analysis/mi25-cu/README.md)

Phase 12 adds an operational CLI for runtime installation, device diagnostics,
local llama.cpp serving, benchmarking and attended Stock qualification. A tiny
model has executed on the development host's **gfx902 RADV GPU**, with 6/6 layers
offloaded and exact CPU-reference tokens. **MI25/gfx900 execution is still NOT_RUN.**

```sh
./install.sh --operator-prefix "$HOME/vegarevive-preview"
"$HOME/vegarevive-preview/bin/vegarevive" doctor
"$HOME/vegarevive-preview/bin/vegarevive" devices
bash scripts/verify.sh
```

See [installation, commands, actual results and limitations](docs/PHASE12.md).
Current source: [phase-12](https://github.com/joryb/VegaRevive/tree/phase-12).
Main remains the preserved Phase 2 branch. Historical SDK/research tooling is
retained; the source-only operator installation excludes analysis archives,
firmware binaries, model weights and third-party runtime binaries.

## Preserved Phase 11 baseline

VegaRevive develops native Vega 10 compute tooling and firmware research for the
AMD Instinct MI25. Phase11 audits pinned community implementations, acquires
immutable runtime layers, verifies selected ROCm6.4.4/7.2.1 library dependencies,
and adds controlled inference benchmark plans. It also compares the supplied
padded WX variant and compiles an independent native gfx900 MXFP4 primitive.

The SDK is `0.11.0-dev`, experimental. Application initialization and physical
MI25 execution with the community runtimes remain NOT_RUN. Static architecture
coverage and passive loader checks do not certify GPU compatibility or performance.
Prior per-device DRM/KFD admission, Stock commissioning and recovery gates remain.
Two physical cards are available; the target workstation is being assembled.

```sh
bash scripts/verify-phase11.sh
python3 -m validation.hardware discover
python3 -m control list
python3 -m dashboard
```

The portable suite runs on a clean clone. Tests that require local ROM
artifacts report a skip. See the [Phase 3 task ledger](docs/phase3-tasks.json),
[Phase 2 baseline coverage](docs/phase2-coverage.json),
[native build instructions](docs/COMPUTE_COMPATIBILITY.md) and
[attended first-boot runbook](docs/FIRST_BOOT_RUNBOOK.md).
The latest source is on [phase-11](https://github.com/joryb/VegaRevive/tree/phase-11).
See the [Phase11 engineering report](docs/PHASE11_REPORT.md),
[task ledger](docs/phase11-tasks.json), [runtime audit](docs/PHASE11_RUNTIME_AUDIT.md),
[deployment commands](docs/PHASE11_DEPLOYMENT.md),
[firmware findings](docs/PHASE11_FIRMWARE.md),
[controlled benchmark protocol](docs/PHASE11_BENCHMARKS.md) and
[QA reproduction instructions](docs/PHASE11_QA.md).
GitHub's default `main` remains the preserved Phase2 baseline; it was not merged
or rewritten. See the [Phase10 report](docs/PHASE10_REPORT.md),
[task ledger](docs/phase10-tasks.json), [QA handoff](docs/PHASE10_QA.md),
[isolated native analysis](docs/PHASE10_REA.md),
[HIP deployment](docs/PHASE10_HIP.md) and
[three-card commissioning guide](docs/PHASE10_PLATFORM.md).

```sh
python3 -m firmware.rea_env --help
python3 -m firmware.coverage --help
python3 -m inference.hip_deployment --help
python3 -m validation.platform --help
python3 -m validation.commission procedure
```

HIP CLI/server version startup is verified with the separately staged matching
runtime. Actual MI25 kernels, inference, display and Windows driver start remain
NOT_RUN. Ghidra12.1.4 works in an isolated CLI/MCP process; the old connection
using12.2 is preserved. No firmware foundation is physically qualified.

The [Phase9 report](docs/PHASE9_REPORT.md), [task ledger](docs/phase9-tasks.json)
and [independent QA handoff](docs/PHASE9_QA.md) distinguish CPU/source/build
evidence from unexecuted physical GPU qualification. Three MI25s have distributed
48GB nominal memory; individual allocations must fit on their selected cards.

Phase9 hardware interfaces are offline/read-only. Clock, voltage, power and
firmware writes remain disabled. Driver encoding bounds are not board-safe
limits. No firmware foundation or signed Windows package is physically qualified.

```sh
python3 -m firmware.smu_commands inventory
python3 -m firmware.features matrix
python3 -m control.capabilities inspect DEVICE_SNAPSHOT.json
python3 -m rocm.resources
```

See [display analysis](docs/PHASE9_DISPLAY.md),
[Windows candidate qualification](docs/PHASE9_WINDOWS.md),
[control capabilities](docs/PHASE9_CONTROLS.md) and the
[isolated modern HIP experiment](docs/PHASE9_COMPUTE.md). Prior Phase8 reports
and the0.8 SDK receipts remain preserved as historical evidence.

Optional application staging uses the existing isolated TheRock base. It neither
replaces host drivers nor downloads models:

```sh
python3 -m inference.comfy.environment plan --profile headless-api --cache CACHE
python3 -m inference.comfy.environment fetch --profile headless-api --cache CACHE
python3 -m inference.comfy.environment stage --profile headless-api --cache CACHE \
    --base THEROCK_ENV --destination NEW_COMFY_ENV
python3 -m inference.comfy.environment verify NEW_COMFY_ENV
python3 -m inference.comfy.environment remove NEW_COMFY_ENV
```

The headless profile excludes sample workflow media, embedded docs and frontend
assets. ComfyUI startup and a weight-free image workflow passed on CPU; complete
GPU model generation, H3 authorization and model sharding remain unqualified.

```sh
cd VegaRevive
python3 -m firmware.parser inspect ../AMD.WX9100.16384.180922.rom
python3 scripts/fetch_mi25_reference.py
python3 -m firmware.parser compare ../AMD.WX9100.16384.180922.rom firmware/reference/mi25-community.local.rom
python3 -m unittest discover -s tests -v
./diagnose.sh
./install.sh --plan
```

The reference fetch verifies both the archive and member SHA-256. The parser
uses Python 3.12's standard library. The REA text exports are tracked under
[firmware analysis](firmware/analysis/rea-wx9100/README.md). Original ROMs,
board backups, and extracted firmware binaries are local inputs.
Raw extraction needs an unused output directory. For optional UEFI
decompression, install `firmware/parser/requirements-efi.txt` in a Python
virtual environment and add `--decompress-efi` to the extract command.

For a fresh clone, place the supplied WX ROM at `firmware/reference/wx9100.local.rom`
or set `VEGAREVIVE_WX_ROM` to its path. Obtain the MI25 reference with the fetch
script above. With the optional decompressor installed, create the EFI fixture
before running the full suite.

```sh
python3 -m firmware.parser extract "${VEGAREVIVE_WX_ROM:-firmware/reference/wx9100.local.rom}" \
    firmware/reference/wx9100-extracted.local --decompress-efi
./scripts/verify-phase2.sh
```

If you already have the extracted driver, set `VEGAREVIVE_WX_EFI` to its path.
The original workspace's sibling ROM and EFI paths also remain supported.

See the [technical report](firmware/analysis/REPORT.md),
[progress log](PROGRESS.md), [compute baseline](docs/COMPUTE_BASELINE.md),
[benchmark status](benchmarks/STATUS.json) and
[board recovery runbook](firmware/recovery/CH341A.md).
Default installation is blocked pending a validated compute manifest.
`hip/run-smoke.sh DEVICE_INDEX` tests a native gfx900 kernel on a prepared
validation host. The pinned Vulkan source builder lives under `inference/`.

## Offline firmware and runtime tools

```sh
python3 -m firmware.branches list
python3 -m firmware.powerplay ../AMD.WX9100.16384.180922.rom
python3 -m control list
python3 -m dashboard
```

The viewer uses loopback port 8765 and can run authenticated synthetic
trials. The runtime CLI exposes read-only capability discovery and a
separately admitted power-cap reduction trial. Both reference firmware
images are research inputs for Stock, Pro and Hybrid development.
See [architecture](docs/ARCHITECTURE.md), [firmware analysis](docs/FIRMWARE_ANALYSIS.md),
[branches](docs/FIRMWARE_BRANCHES.md), [validation queue](docs/HARDWARE_VALIDATION.md),
[control center](docs/CONTROL_CENTER.md) and [compute compatibility](docs/COMPUTE_COMPATIBILITY.md).

`./scripts/verify-phase2.sh` runs the suite and reproduces the saved reports.
`./install.sh --stage-vulkan NEW_DIRECTORY` builds the pinned Vulkan lane
in an isolated directory. Use `./install.sh --stage-hip NEW_DIRECTORY --with-blas`
for the pinned Ubuntu HIP candidate and `./uninstall.sh --clean-hip DIRECTORY --confirm-delete`
to remove its isolated build products. Physical MI25 validation and the
production installer remain blocked.

## Phase 4

The experimental SDK carries version-pinned runtime acquisition, a
native gfx900 HIP microkernel build and an attended qualification path.
Use the [Phase 4 runbook](docs/PHASE4.md) for deployment and validation,
and the [coverage matrix](docs/phase4-coverage.json) for remaining work.

## Phase 5A and Phase 5B

Phase 5A adds deterministic research profiles, firmware dependency checks,
optimization evidence evaluation and platform readiness. Phase 5B adds
bounded Windows driver inspection, native-ID compatibility research,
Universal firmware planning and read-only PowerShell diagnostics.

```sh
bash scripts/verify-phase5.sh
bash scripts/verify-phase5b.sh
python3 -m firmware.research graph ROM --module powerplay --format markdown
python3 -m drivers.windows report
python3 -m validation.research_queue windows
python3 -m validation.readiness
```

[Phase 5A report](docs/PHASE5_REPORT.md) · [Phase 5B report](docs/PHASE5B_REPORT.md)

## Phase 6 implementation and evidence

[Phase 6 report](docs/PHASE6_REPORT.md) · [Task ledger](docs/phase6-tasks.json) ·
[Windows collectors](docs/WINDOWS_COMPUTE.md) · [Thermal admission](docs/THERMAL_QUALIFICATION.md) ·
[Managed workloads](docs/MULTI_GPU_EXECUTION.md) · [AI qualification](docs/AI_ACCELERATION.md).

An original AMD PRO Server 17.Q4 INF contains an active native
`1002:6860&REV_01` rule labeled Radeon Pro V320. Its catalog membership and
kernel signing policy passed on the recorded hosted Windows runner.
This is a revision-specific driver candidate; physical MI25 installation,
Windows 11 admission and initialization remain untested. Other inspected
historical packages and newer candidates do not establish a universal native
MI25 match. Driver packages and firmware binaries remain outside Git.

The native Linux collectors compile with explicit gfx900 code generation.
Windows software-adapter numerical tests, CPU LLM inference and CPU Torch
operator tests have separate evidence. None establishes physical GPU
correctness or performance. Full native HIP llama.cpp, complete image/video
application environments, checkpoint conversion and device model-sharding
remain unfinished offline tasks. See the ledger before planning deployment.

## Phase 7 developer preview

The runtime manager, transactional environment manager, commissioning report and
optional ComfyUI tooling integrate the earlier labs. GPU production activation
and MiniMax H3 execution remain unqualified. No firmware cross-flash is required
by the Stock compute qualification path.

```sh
bash scripts/verify-phase7.sh
python3 -m compute.runtime discover
./install.sh --plan
python3 -m validation.commission discover
python3 -m inference.comfy audit
```

[Phase7 report](docs/PHASE7_REPORT.md) · [Task ledger](docs/phase7-tasks.json) ·
[Installer](docs/INSTALLER.md) · [Runtime selection](docs/RUNTIME_MANAGER.md) ·
[Commissioning](docs/PHASE7_COMMISSIONING.md) · [ComfyUI](docs/COMFYUI_INTEGRATION.md) ·
[MiniMax H3 constraints](docs/MINIMAX_H3_COMPATIBILITY.md).
