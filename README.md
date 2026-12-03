# VegaRevive

VegaRevive develops a native Vega 10 compute stack and firmware research
tools for the AMD Instinct MI25. Phase 5 adds source-bound research profiles,
dependency validation, Windows driver package inspection and cross-platform
qualification preparation to the existing isolated Ubuntu 24.04 compute SDK.
Runtime optimization is exercised with synthetic devices. Physical GPU
execution and Windows compatibility remain unqualified. The physical
validation queue begins with an unmodified MI25 and verified SPI backup.

```sh
./scripts/verify-phase5.sh
./scripts/verify-phase5b.sh
python3 -m validation.hardware discover
python3 -m control list
python3 -m dashboard
```

The portable suite runs on a clean clone. Tests that require local ROM
artifacts report a skip. See the [Phase 3 task ledger](docs/phase3-tasks.json),
[Phase 2 baseline coverage](docs/phase2-coverage.json),
[native build instructions](docs/COMPUTE_COMPATIBILITY.md) and
[first-boot validation](docs/HARDWARE_VALIDATION.md).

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
