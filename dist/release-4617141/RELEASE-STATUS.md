# VegaRevive workstation commissioning release

Source commit `461714183b9d91b071091bcca85e4bd1c2197b7f` on `phase-12`. This release is ready to install and start attended qualification on Ubuntu 24.04 x86-64. Physical MI25 results are pending.

## Driver and runtime audit

| Component | Status on the target | Evidence and remaining work |
|---|---|---|
| Ubuntu AMDGPU/KFD | Complete but awaiting physical hardware validation | Uses Ubuntu’s signed, kernel-ABI-matched packages. AMDGPU ran on a physical GFX902. Verify each MI25’s PCI resources, DRM node, firmware initialization and KFD access. |
| Native Windows MI25 driver | Complete but awaiting physical hardware validation | Installer detects the exact PCI instance and revision, verifies the original AMD package and catalog, and binds the driver to the chosen device. REV_00 selects Enterprise 19.Q1.1 and REV_01 selects PRO Server 17.Q4. Windows CI tested SetupAPI and the original REV_01 catalog. Windows driver start, rollback and compute on MI25 are pending. |
| WX9100 firmware route | Blocked | Offline ROM inspection and comparison are available. Stock qualification requires native MI25 identity. Cross-board electrical compatibility, WX9100 boot and Mini DisplayPort still require separate board evidence. |
| Isolated ROCm 7.2.1 and HIP | Complete but awaiting physical hardware validation | Pinned community runtime installation and loader checks passed. All 99 selected rocBLAS kernel files decoded as native gfx900. The optional HIP module contains 89 gfx900 objects and loads after relocation. HIP inference passed on GFX902. The MI25 is outside AMD’s official ROCm 7.2.1 support matrix. |
| Vulkan/RADV and llama.cpp | Complete but awaiting physical hardware validation | Pinned c08d28d binaries load on Ubuntu 24.04. The AMD GFX902 executed the Vulkan numerical probe and model inference. A clean Ubuntu image passed the packaged software Vulkan reference. MI25 execution is pending. |
| OpenCL | Partially implemented | The device-bound numerical probe and Ubuntu ICD retrieval are included. The actual hardware provider and numerical execution must be established on the target. |
| Windows DXGI, D3D12 and DirectML | Complete but awaiting physical hardware validation | Compiled x64 executable included. Windows CI enumerated adapters and passed the explicit software references. Select each MI25 by LUID for physical validation. |
| Three-card inference, PCIe transfers and RCCL | Complete but awaiting physical hardware validation | Compiled collectors and layer-split benchmarks are included. Single-device Stock evidence, VRAM and transfers precede collective tests. Measure P2P or host-staged transfers and scaling. Each GPU has its own VRAM allocation. |
| VRAM and thermal tests | Complete but awaiting physical hardware validation | Native gfx900 probes resolve against the pinned HIP runtime. An attended watchdog requires reviewed sensors, cooling feedback and driver logs. VRAM coverage is based on available allocatable memory. |
| Clock, voltage and power controls | Partially implemented | Readout and offline reversible PowerPlay tools are included. Live clock/voltage control and upward TDP tuning are unavailable in this release. |
| ROM backup, verification and recovery tools | Complete and tested | Three-read verification, exact checksums, original archives and read-only analysis passed file-based tests. Verify physical programmer setup and read independence on each card. |
| Automatic or production-qualified firmware flashing | Not implemented | Firmware work is read-only or offline in this distribution. An authorized external-programmer operation requires separate physical recovery evidence. |
| GPT-OSS inference and isolated PyTorch | Partially implemented | llama.cpp contains GPT-OSS architecture support and the optional MXFP4 HIP path. PyTorch acquisition is pinned. Full GPT-OSS and PyTorch execution on MI25 are pending. |

## Install and qualify

Verify `SHA256SUMS` with `sha256sum -c SHA256SUMS` from this directory. Start with the Full Deployment archive, or use an individual ZIP with its own prefix. Extract as the operator before using sudo.

```bash
unzip VegaRevive-Full-Deployment.zip -d vegarevive-setup
cd vegarevive-setup
./install.sh --dry-run
sudo ./install.sh --system-deps --grant-gpu-access
# Start a new login session after the group change.
cd /srv/vega/app
./diagnose.sh
./collect-logs.sh --output "$HOME/vega-first-boot.json"
bin/vegarevive install --backend hip --cache /srv/vega/cache
```

The full installer registers the packaged Vulkan runtime when its libraries are available. The last command retrieves the immutable community HIP runtime, native libraries and the matching llama.cpp application. Use `sudo ./install.sh --with-rocm` to request that acquisition during setup. For an isolated HIP compiler and BLAS laboratory, use the pinned package installer below. The archived First Boot Runbook describes the corresponding PyTorch laboratory.

```bash
export PYTHONPATH=/srv/vega/app/lib/vegarevive
export PYTHONDONTWRITEBYTECODE=1
python3 -m rocm.lab stage /srv/vega/noble-hip --with-hipblas
python3 -m validation.commission procedure
python3 -m validation.stock discover
```

1. Use stock firmware on one card. Verify board identity, power and cooling. Make three independent SPI reads and preserve a verified original and recovery copy.
2. Bind the Stock record to the card’s actual PCI address. Check BAR allocation, negotiated link, DRM/KFD permissions, sensor validity and kernel log access. Install reviewed board-specific thermal and tachometer criteria before load.
3. Run the HIP, Vulkan, OpenCL, BLAS and PyTorch numerical stages. Advance through 10 seconds, 60 seconds and 30 minutes of sustained validation. Then check VRAM, transfers and a small pinned GGUF model. Use the exact Stock commands in `app/share/vegarevive/FIRST_BOOT_RUNBOOK.md`.
4. Repeat the independent qualification for the other two cards. Validate two cards together before adding the third. Use `verify-rocm.sh --collectives --board-state` once per selected board on the same command line. Use `benchmark-multi.sh --devices 0,1,2 --board-state` with three board states, the local model path, and the chosen backend.
5. Test Windows separately. The Windows tools are also in Full Deployment under `Windows/`. Use native x64 Python, 7-Zip and Windows SDK SignTool. For multiple MI25s pass the exact `-InstanceId`.

```powershell
.\windows\mi25-driver.ps1 -Action Install -CachePath .\cache -OutputPath .\install-result
$sha = (Get-Content .\compute\build.json -Raw | ConvertFrom-Json).executable_sha256
.\windows\run-compute.ps1 -Executable .\compute\vr-windows-compute.exe -ExpectedSha256 $sha -Probe inventory
```

For driver rollback use `-Action Uninstall -Installation .\install-result\installation.json -OutputPath .\rollback-result`. AMD driver files are retrieved from the locked originals. Windows uses its inbox DirectML, or `windows/build-compute.ps1 -RuntimeOnly -OutputDirectory NEW_DIRECTORY` retrieves the pinned DirectML NuGet DLL separately.

Use the original extracted `install.sh --repair` to restore verified files. Run `/srv/vega/app/uninstall.sh` as the installing operator to remove managed executables. Compilers, caches, model files, logs, evidence, Ubuntu packages and OS group changes have separate lifecycles.

## Verification and storage

- Linux host suite ran 458 tests with 441 passes and 17 skips. The final Linux and Windows CI jobs passed in workflow run 48605294400. Windows executable provenance is run 48603215405, built with MSVC 19.52.37029.0 and Windows SDK 10.0.26100.0.
- Ubuntu installation, tamper rejection, repair and removal passed. A fresh Ubuntu 24.04 container used digest `sha256:168a88cc61bdd95c8f871e3903d4e0a525e340c2b28a70dadd6d1503ecc7c391` and passed installation, the 64-element Vulkan software fixture and removal. The final Full archive also passed authenticated CPU inference plus GFX900 HIP module loader resolution and runtime uninstallation.
- All six standalone Linux component ZIPs passed dry-run, installation, diagnostics and uninstall. The extracted Firmware Tools parsed the retained MI25 reference. Its optional flashrom dependency and the Diagnostics OpenCL ICD were absent on the development host. The standalone Windows ZIP passed extraction and x64 executable digest verification.
- The full archive expands to about 118 MiB. Reserve at least 0.5 GiB for archives and installed executable copies, plus space for Ubuntu packages.
- Budget at least 12 GiB free for cold ROCm staging on one filesystem. Locked compressed layers total 7.08 GiB, destination extraction is budgeted at 1.75 GiB, and acquisition reserves another 2 GiB. Prefer at least 20 GiB when adding the isolated compiler or PyTorch, and 30 GiB when combining both. GGUF models and their caches are extra.
- Reserve 3 GiB temporarily for the Windows AMD package download and extraction. Windows binaries and libraries supplied by AMD are not redistributed. Hardware firmware, ROM originals and model weights are not in the ZIPs.
- [AMD ROCm 7.2.1 compatibility entry](https://rocm.docs.amd.com/en/docs-7.2.4/compatibility/compatibility-matrix.html)
- [Final Linux and Windows CI](https://github.com/joryb/VegaRevive/actions/runs/48605294400)
- [Windows collector build provenance](https://github.com/joryb/VegaRevive/actions/runs/48603215405)

## Archive bytes and SHA-256

| Archive | Bytes | SHA-256 |
|---|---:|---|
| VegaRevive-AI-Runtime.zip | 32,787,484 | `5f303f9266d4668db2ecd714c4d723ff0221d51048784b7e3f1ce551d8552d84` |
| VegaRevive-Diagnostics.zip | 10,286,303 | `13d6a08459dace127d3f4f0745e4f4a58f7047b3334ac1c3efc73e2cb393c3ca` |
| VegaRevive-Firmware-Tools.zip | 690,719 | `f037dcf3e8dc359eb9b0d3da881910532abb1878fea9b7fce4322b2d006848c7` |
| VegaRevive-Full-Deployment.zip | 33,069,534 | `fd247d695759d3710375995cdff3483f49ba5be2540acd91fffe9ee2ddee7ed7` |
| VegaRevive-Linux-Driver.zip | 704,192 | `7376fd26458d52889c9612335ccb1eccbc2732812f7509e299dd22bd5e788efa` |
| VegaRevive-ROCm-gfx900.zip | 10,271,288 | `b018bb87e1c8d6d256dce54e29f8694b3919b041b63e40209b7c0b6363f0b9df` |
| VegaRevive-Vulkan-Compute.zip | 23,205,428 | `3589fce6fc24cd302310d886e2429f8591c6de6e33aa6b74e952ac58a1efec78` |
| VegaRevive-Windows-Driver.zip | 279,882 | `d389d217dc302dea321a0b94ed97d67c1b8d362af8534cf24e38adf1ec089bfb` |
