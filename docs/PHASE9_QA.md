# Independent Phase9 QA handoff

Use a clean `phase-9` checkout. No proprietary ROM/driver package, model weights,
GPU or privileged write is needed for the default verification. Inspect the
commit bound to each saved receipt before comparing it with a later tree.

```sh
bash scripts/verify-phase9.sh
python3 -m unittest discover -s tests -v
python3 -m firmware.smu_commands inventory
python3 -m firmware.smu_commands decode 0x21 --parameter 7 --response 0xfd
python3 -m firmware.features matrix
python3 -m sdk.bundle plan
```

Expected: source/offline/synthetic/CPU tests pass; optional local ROM and Torch
tests explicitly skip on a clean clone. The example command is encoding-valid
but the recorded firmware response is FAIL, actual applied value UNKNOWN and
physical execution disabled. No GPU operation occurs.

To independently compile against the small hash-locked original source files:

```sh
python3 -m firmware.smu_commands fetch-sources /absolute/new-smu-cache
VEGAREVIVE_P9_SOURCES=/absolute/new-smu-cache bash scripts/verify-phase9.sh
python3 -m firmware.smu_commands source-abi /absolute/new-smu-cache \
  --output /absolute/new-cpu-abi-build
```

Expected: generated inventory reproduces byte for byte;96 command IDs,32 masks,
265 VID conversion cases and3 packed layouts pass compiled source checks.
Compiler/binary hashes can differ with the compiler and build path; source ABI
semantics must agree. CPU execution is not physical GPU certification.

With owner-provided local ROMs only:

```sh
python3 -m firmware.consumers MI25_ROM --sources /absolute/new-smu-cache
python3 -m firmware.display_compat compare MI25_ROM WX9100_ROM
python3 -m unittest discover -s tests -p test_phase9_display.py -v
```

Compare the saved exact reference digests first. Confirm9 WX raw paths become6
Linux connector candidates, MI25 remains0, unknown physical mapping remains
UNKNOWN and all40-byte candidate table payloads remain BLOCKED. A correct
checksum or matching GPIO definition must not authorize image generation.

Windows-specific tests:

```powershell
python -m unittest discover -s tests -p test_phase9_windows.py -v
.\tests\windows-phase9-smoke.ps1
```

The PowerShell smoke uses synthetic providers and no registry/driver changes.
Verify exact instance filtering, rejected stale/cross-card observations,
decorated Models precedence and signing evidence digest binding. Investigate
any tendency to treat `R7500DS` as known physical compatibility: its semantics
remain unresolved. Actual candidate trials need owner authorization separately.

SDK verification and staging:

```sh
python3 -m sdk.bundle verify /external/VegaRevive-SDK-0.9.0-dev.tar.gz
python3 -m sdk.bundle stage /external/VegaRevive-SDK-0.9.0-dev.tar.gz /external/new-sdk
cd /external/new-sdk
bash scripts/verify-phase9.sh
```

Check source commit, SHA-256, manifest members, licensing notices, firmware
exclusions, production gates and deterministic replay. Do not install host
drivers. `PHASE9_COMPUTE.md` contains the matching development staging/build
reproduction and precise failed experiments. Storage must be checked afresh;
the filesystem changed during this session independently of VegaRevive.

Primary hypotheses still needing physical evidence: accepted clock/voltage
states, actual power scope, SMU admission, SMC3.1 consumption, UMC bit meaning,
physical connector wiring, GOP/OS visible output and Windows device start.

Additional acceptance checks:

```sh
python3 -m unittest discover -s tests -p test_phase9_linked.py -v
python3 -m rocm.inventory --linked-library /external/hip-build/bin/libggml-hip.so.1.1.1
python3 -m inference.hip_package verify /external/llama-hip-gfx900.tar.gz
```

Expect143 native gfx900 HSA images for the recorded linked-library digest.
Other builds may differ; compare exact compiler/source/flags before interpreting
a count difference. Reject truncated, overlapping or architecture-mismatched
images. Verify artifact content and licensing without loading its libraries.
Compilation and archive integrity must leave hardware execution NOT_RUN.

Two portability defects were repaired using actual Windows CI evidence:
short8.3 TEMP names must compare by canonical identity, and SHA-bound research
JSON must retain LF bytes on checkout. `.gitattributes` enforces the latter;
the digest comparison remains strict. A transient raw GitHub HTTP429 caused a
source-oracle job failure; bounded retry and superseded-run cancellation were
added without skipping acquisition, hashing, oracle compilation or failures.

The reviewed resource API now rejects unsafe direct-call paths, nonfinite
available-memory claims and aliases that could overwrite extracted files.
Source readers reject FIFOs, symlinks, growth and out-of-range table offsets.
Verify these regressions on the final checkout as well as the original tests.
