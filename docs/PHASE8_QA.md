# Independent Phase 8 reproduction for Blot

Use Ubuntu24.04/Python3.12 and a clean `phase-8` checkout. Do not run hardware
commands on the development VPS. No ROM, driver or model binaries are in Git.
Use a scratch filesystem with at least 2GiB free for the ordinary tests; the
optional TheRock/Comfy environments require substantially more space.

```sh
git fetch origin
git switch phase-8
git status --short
bash scripts/verify-phase8.sh
python3 -m unittest discover -s tests -p test_phase8_access.py -v
python3 -m unittest discover -s tests -p test_phase8_compute.py -v
python3 -m unittest discover -s tests -p test_phase8_environment.py -v
python3 -m unittest discover -s tests -p test_phase8_llama.py -v
```

The first fixture must show GPU2 blocked while GPU1 remains accessible.
Inspect the explicit synthetic sysfs major/minor and back-pointer mismatches.
KFD loss must block HIP without changing another device's render accessibility.
Scheduler/planner allocation must exclude inaccessible or duplicated devices.
No JSON label may create COMPUTE_VALIDATED or production authority.

ROM-dependent tests skip without local firmware. Optional UPP comparison needs
the existing pinned source checkout; use VEGAREVIVE_UPP_SOURCE if available.
Torch execution tests skip under system Python; those skips are not GPU passes.
On constrained hosts set TMPDIR to a filesystem with the required reserve.

## Optional isolated numerical references

Prepare the existing pinned TheRock base with `rocm.torch_lab`, using its locked
cache and separate workspace. Do not modify global drivers. Then:

```sh
python3 -m inference.comfy.environment fetch --profile headless-api --cache CACHE
python3 -m inference.comfy.environment stage --profile headless-api --cache CACHE \
  --base THEROCK_ENV --destination NEW_COMFY_ENV
python3 -m inference.comfy.environment verify NEW_COMFY_ENV
NEW_COMFY_ENV/bin/python -m unittest tests.test_phase4.OperatorTest \
  tests.test_phase6_operators tests.test_phase7_quantized tests.test_phase8_compute -v
```

The test environment is explicitly a base overlay; verify the base separately.
Removal refuses modified or untracked files. An executed environment may contain
new bytecode; preserve and inspect it rather than forcing removal.
The original session's candidate is now a verified local archive, not an active
environment. Its source and compressed-file digests are recorded under
`benchmarks/phase8/environment-archive.json`; it references the original separate
TheRock base and must not be treated as a self-contained runtime distribution.

Stage pinned ComfyUI source using the existing `inference.comfy stage-source`
command. No model download is needed:

```sh
python3 -m inference.comfy cpu-smoke --python NEW_COMFY_ENV/bin/python \
  --source COMFY_SOURCE --output NEW_CPU_WORKFLOW_REPORT
NEW_COMFY_ENV/bin/python -m inference.comfy.operator_probe --source COMFY_SOURCE \
  --convrot-reference PINNED_CONVROT_SOURCE/convrot.py --output NEW_OPERATOR_REPORT.json
```

The ConvRot source must match `inference/comfy/upstream-lock.json`. Obtain only
that permitted source file, not model weights. Expected CPU results: all4,096
image pixels correct;15 upstream operator comparisons covering5,261 values.
H3 eligibility and model execution must still show NOT_RUN/BLOCKED.

## Native build and SDK

```sh
bash kernels/build-gfx900-ops.sh PINNED_NOBLE_HIP_LAB NEW_NATIVE_BUILD
python3 -m sdk.bundle package NEW_SDK.tar.gz --native-ops NEW_NATIVE_BUILD \
  --llama-build EXISTING_PINNED_LLAMA_BUILD --vram-build EXISTING_VRAM_BUILD
python3 -m sdk.bundle verify NEW_SDK.tar.gz
python3 -m sdk.bundle stage NEW_SDK.tar.gz NEW_SDK_DIRECTORY
cd NEW_SDK_DIRECTORY
bash scripts/verify-phase8.sh
```

The source tree must be committed and clean for packaging. The generated archive
contains source, receipts and explicitly permitted native tools, not firmware,
AMD driver packages, Torch libraries or model weights. Compare its SHA against
`benchmarks/phase8/sdk.json`. Developer-preview integrity is not certification.

## First physical MI25 execution

Follow `FIRST_BOOT_RUNBOOK.md` in full for each board. Create private evidence
directories outside Git, verify power/airflow, obtain three independently
matching SPI reads, archive the original and bind each Stock state before load.

```sh
python3 -m validation.commission procedure
python3 -m validation.stock discover
python3 -m compute.runtime discover
python3 -m control.access ACTUAL_PCI_BDF --hip
python3 -m validation.stock plan BOARD_STATE
python3 -m validation.stock pci BOARD_STATE ACTUAL_PCI_BDF
python3 -m validation.stock driver BOARD_STATE
python3 -m validation.stock monitoring BOARD_STATE --policy REVIEWED_BOARD_POLICY.json --tach REAL_TACH_FILE
python3 -m validation.stock run BOARD_STATE hip --hip-index ACTUAL_INDEX --hip-lab HIP_LAB --attended
python3 -m validation.stock run BOARD_STATE torch --hip-index ACTUAL_INDEX --torch-lab TORCH_LAB --attended
```

Earlier prerequisites remain enforced. Do not invent a tachometer, threshold,
power policy, serial, PCI index or firmware hash. Repeat independently for every
card before dual/triple-GPU work. Use the existing monitored runbook for Vulkan,
BLAS, VRAM, transfers, inference and sustained thermal stages. No flashing or
runtime tuning authorization is conveyed by these commands.
