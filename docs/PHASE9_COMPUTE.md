# Phase9 modern HIP development experiment

Scope: isolated development staging and native gfx900 **compilation only**.
GPU execution, correctness and performance remain NOT_RUN. Existing Noble and
TheRock environments are preserved. No global driver or operating-system
configuration is modified.

The Phase8 development blocker was revisited after read-only inspection
confirmed `/srv/host` is now a separate filesystem with approximately13GB free.
`/tmp` remains on the constrained root filesystem. VegaRevive did not resize,
mount, delete unrelated files or perform this storage change.

The matching original AMD development wheel is pinned in `rocm.hip_devel`:

- Version `10.1.0a20260823`,611,346,229 bytes.
- SHA-256 `153cfb92551f37f186f1960b94f4631eaf77079ef6fb81d07556a504cd4c622c`.
- Original AMD HTTPS URL and permitted same-publisher redirect appear in code.
- Digest is the complete original TLS acquisition observation; the inspected
  publisher index did not supply an independent package digest.
- Nested tar size2,957,772,800 bytes; streaming extraction produced20,588
  members and2,922,173,963 file bytes without materializing a second tar copy.
- Original notices remain in the external development tree. No wheel/runtime
  binary is committed or included in the SDK.

Bounded ZIP metadata inspection handles ZIP64 member sizes. It downloads only
66,242 metadata bytes and explicitly provides **no package-integrity approval**.
The full package is separately SHA-256 checked before staging.

```sh
python3 -m rocm.resources
python3 -m rocm.devel_metadata
python3 -m rocm.hip_devel fetch /external/existing-cache
python3 -m rocm.hip_devel stage /external/existing-cache/rocm_sdk_devel-10.1.0a20260823-py3-none-linux_x86_64.whl \
  /external/new-development-tree --base /preserved/therock/lib/python3.12/site-packages
```

The base must match the retained TheRock date. Staging extracts only permitted
archive members using the data safety filter; traversal, special files,
duplicates and resource overruns are rejected. The new development directory
contains explicit sibling dependency links to the preserved core/libraries.
It is an experimental development environment, not a self-contained portable
runtime distribution. Partial failures remain visible for diagnosis.

Configurable storage roles:

```sh
export VEGAREVIVE_WORK_ROOT=/absolute/external/work
export VEGAREVIVE_BUILD_DIR=/absolute/external/build
export VEGAREVIVE_CACHE_DIR=/absolute/external/cache
export VEGAREVIVE_ARTIFACT_DIR=/absolute/external/artifacts
export VEGAREVIVE_TMP_DIR=/absolute/external/temp
python3 -m rocm.resources --build-bytes 2957772800 --cache-bytes 611346229 \
  --memory-bytes 1073741824 --jobs 1
```

This resource plan is read-only and adds requirements sharing a filesystem.
It neither reserves memory nor configures cgroups; actual builders retain their
explicit directory/concurrency arguments. Admission must be checked again
immediately before allocation. Swap is not substituted for available RAM.

The pinned llama.cpp source is commit
`7d58ebd90fb169f49ef5c55c953ef8c8e1413096`; its existing clean source checkout is
reused. The first native HIP CMake compiler test failed with “cannot find ROCm
device library”. The binaries are in the preserved core and development
metadata is separate. Passing explicit `--rocm-path`, `--rocm-device-lib-path`
and `--hip-path` resolves that configuration failure. No `-nogpulib` workaround,
architecture spoof, source patch or global SDK installation is used.

See the build receipt under `benchmarks/phase9/` for final compilation status,
exact flags, build logs and remaining errors. A successful build cannot establish
GPU library coverage or model inference. No GPU startup or benchmark is allowed
by this Phase9 offline experiment.

## Completed native build and artifact delivery

`llama-cli`, `llama-bench` and `llama-server` compiled and linked successfully.
An incremental replay through the reviewed builder also passed. The build used
one job, low scheduling priority and a2GiB virtual-address-space limit. The
updated builder directs compiler temporary files into a private build-local
directory, or a validated `VEGAREVIVE_TMP_DIR`, instead of relying on `/tmp`.

```sh
bash inference/build-llama-hip.sh /external/pinned-llama-source \
  /external/development-tree/_rocm_sdk_devel /external/new-or-bound-build
python3 -m rocm.inventory --linked-library \
  /external/new-or-bound-build/bin/libggml-hip.so.1.1.1
python3 -m inference.hip_package package --source /external/pinned-llama-source \
  --build /external/new-or-bound-build --output /external/llama-hip-gfx900.tar.gz
python3 -m inference.hip_package verify /external/llama-hip-gfx900.tar.gz
```

All143 explicit GPU objects in the newly linked HIP library were inspected,
including their declared targets and ELF flags. All are gfx900 HSA code objects
with ABI4. This is complete coverage of the recognized `.hip_fatbin` bundles
in **that library**, not every dependent ROCm library. Static softmax ISA was
also inspected. No improvement in performance or numerical GPU correctness is
claimed. Unsupported container forms fail rather than being silently skipped.

The local optional build archive is
`/srv/host/apps/rea/vegarevive-phase9/llama-hip-gfx900-7d58ebd.tar.gz`:
76,708,478 bytes, SHA-256
`c43d177bec0e5913d356dd231d2297a77c3b45f3a26403b732ef1ee1e933aebd`.
It contains VegaRevive's pinned MIT llama build and required upstream notices.
No AMD runtime, driver, firmware or weights are included. Manifest validation
rejects unsafe paths, links and claims of hardware certification. The large HIP
library is delivered separately so the standard SDK's strict size bounds stay
intact. Neither archive is a hardware-qualified production installation.

The retained ELF RUNPATHs refer partly to the development runtime. On the target,
stage the matching runtime separately and configure its approved library search
paths; validate relocation and dependencies before admitting GPU execution.
This archive therefore saves compilation work but is not a complete standalone
ROCm distribution. No startup, GPU probe, inference or benchmark was executed.
