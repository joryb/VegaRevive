# VegaRevive

Vega 10 MI25 compute platform development. Phase 1 provides an offline
firmware toolkit, a reproducible comparison and the initial Ubuntu 24.04
compute validation tools.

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

## Phase 2

```sh
python3 -m firmware.branches list
python3 -m firmware.powerplay ../AMD.WX9100.16384.180922.rom
python3 -m control list
python3 -m dashboard
```

The viewer is available on loopback port 8765. Phase 2 adds a read-only
capability inventory and a guarded local runtime power-cap experiment.
Both reference firmware images are maintained as research inputs.
See [architecture](docs/ARCHITECTURE.md), [firmware analysis](docs/FIRMWARE_ANALYSIS.md),
[branches](docs/FIRMWARE_BRANCHES.md), [validation queue](docs/HARDWARE_VALIDATION.md),
[control center](docs/CONTROL_CENTER.md) and [compute compatibility](docs/COMPUTE_COMPATIBILITY.md).

`./scripts/verify-phase2.sh` runs the suite and reproduces the saved reports.
`./install.sh --stage-vulkan NEW_DIRECTORY` builds the pinned Vulkan lane
without installing packages system wide. Physical MI25 validation and the
production installer remain blocked.
