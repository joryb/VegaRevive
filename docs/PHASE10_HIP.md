# Phase10 native HIP user deployment

Phase10 completes private relocation and **no-GPU loader/version startup** for
the existing native gfx900 llama build. It preserves the Phase9 build, archive,
development tree and matching TheRock base. No kernel recompilation, system
installation, root command, driver change or firmware operation is required.
GPU inference, correctness, dependent-library dispatch coverage and performance
remain **NOT_RUN**.

The code is `inference/hip_deployment.py`; Phase9 archive content verification
remains in `inference/hip_package.py`. All native executables, AMD runtime files,
notices acquired for the local artifact and large inventories stay outside Git.
The small receipts in `benchmarks/phase10/hip-*.json` describe the actual run.

## Confirmed defects and repairs

The preserved llama ELF search paths contain absolute development/build paths.
Several also contain empty colon-separated entries, which allow current working
directory lookup. The old optional archive consequently could not establish
isolated arbitrary relocation.

The new stager verifies the exact Phase9 input archive SHA-256 and pinned llama
commit, then changes **copies** of llama ELF search strings to `$ORIGIN`.
`libggml-base.so.1` has no search tag and remains byte-identical. The rewrite
shortens existing `.dynstr` storage, clears the old bytes and preserves file
size, section layout and compiled GPU code. It rejects insufficient space,
links, hardlinked copies and overlaps with NEEDED, SONAME, symbol and GNU version
strings, including suffix-sharing strings. No AMD runtime ELF is edited.

Three generated launchers resolve their own installation directory and supply
only that deployment's application, core, BLAS, LLVM and packaged system
compatibility directories through `LD_LIBRARY_PATH`. Their native child
processes receive a small explicit environment. Inherited loader injection,
ROCm development prefixes and architecture overrides are excluded. Each launcher
accepts ordinary argument arrays, including spaces. Use these launchers rather
than invoking `bin/` executables without the required private runtime paths.

The separately acquired runtime retains the original sibling
`_rocm_sdk_core`/`_rocm_sdk_libraries` layout, relative runtime RPATHs, BLAS
metadata and device packs. Every selected installed runtime file is checked
against its distribution RECORD before copying. Identical shared namespace
records are permitted; conflicting entries, changed files, missing files,
special files and unapproved notice links fail closed. Original wheel digests
remain pinned in `rocm/therock-torch-eager-lock.json`. Installed RECORD checks
establish consistency with the preserved installed metadata; they are not a
fresh independent verification of original wheel acquisition.

The deployment manifest hashes all application, runtime, launcher and notice
files and records permissions. Verification rejects changes or extra files.
The original base and build are read-only inputs; unrelated artifacts are never
removed. Incomplete directories created by this run were removed only after
recording the failed attempts and checking that they contained no runtime or
completed manifest.

## Reproduce staging and qualification

The exact input archive is
`/srv/host/apps/rea/vegarevive-phase9/llama-hip-gfx900-7d58ebd.tar.gz`, SHA-256
`c43d177bec0e5913d356dd231d2297a77c3b45f3a26403b732ef1ee1e933aebd`.
The original development staging is TheRock `10.1.0a20260823`, wheel SHA-256
`153cfb92551f37f186f1960b94f4631eaf77079ef6fb81d07556a504cd4c622c`.

Acquire original compiler notices from compiler commit
`0bace1908348b840e6aa1b4b6e12151dae208158` into an external directory:

- `LLVM-LICENSE.TXT`: original `llvm/LICENSE.TXT`, SHA-256
  `8d85c1057d742e597985c7d4e6320b015a9139385cff4cbae06ffc0ebe89afee`.
- `AMD-device-libs-LICENSE.TXT`: original `amd/device-libs/LICENSE.TXT`, SHA-256
  `a4e8e3ba6e9255928a29d3085f929de402e61413cb0c49276e16b558effa8a2a`.

The source URLs and observed original text hashes are recorded in the licensing
receipt. This separates LLVM's Apache 2.0 with LLVM exception license and the
AMD device libraries' University of Illinois/NCSA notice from llama's MIT
license. Original HIP, COMGR, ROCr, BLAS, solver and other matching component
notices are also retained. The full private runtime includes additional
component terms; preserving notices does not authorize public redistribution.

```sh
python3 -m inference.hip_deployment stage \
  --archive /external/llama-hip-gfx900-7d58ebd.tar.gz \
  --base /preserved/therock/lib/python3.12/site-packages \
  --devel /external/matching-devel/_rocm_sdk_devel \
  --compiler-notices /external/compiler-notices \
  --destination /external/new-private-deployment

python3 -m inference.hip_deployment verify /external/new-private-deployment
python3 -m inference.hip_deployment runtime-audit /external/new-private-deployment
python3 -m inference.hip_deployment startup /external/new-private-deployment

# Export application, launchers and notices, excluding all AMD runtime binaries.
python3 -m inference.hip_deployment export /external/new-private-deployment \
  /external/llama-hip-gfx900-relocated.tar.gz
python3 -m inference.hip_package verify /external/llama-hip-gfx900-relocated.tar.gz
```

The stager requires a new external destination and at least 1GiB of free disk
and RAM beyond its admitted requirements. This run copied approximately 4.2GB
of file payload, including the full matching runtime. It used the separate
`/srv/host` filesystem; compiler work and large temporary extraction did not
use `/tmp`. Staging is sequential and never rebuilds the completed kernels.
The relocated archive contains only the MIT application build, launchers and
attribution texts. A recipient must separately acquire and stage the matching
runtime, then repeat target ABI and loader qualification.

## Actual validation and its limits

The deployment was moved from its staging directory to
`/srv/host/apps/rea/vegarevive-phase10/hip/relocation path with spaces/native gfx900`.
The original staging directory no longer exists. Native startup and loader
resolution passed before and after this move; final loader receipts parse
complete paths containing spaces, reject unparsed resolution edges and require
all HIP/BLAS/runtime edges. The parser regression prevents silently omitting
private dependencies whose paths contain spaces.

| Check | Actual result |
| --- | --- |
| Native linked llama GPU images | 143 gfx900 HSA objects, exclusively ABI4 |
| Runtime explicit device-file inventory | 131 files, 883 images; 856 gfx900 and 27 other targets |
| gfx900 runtime image ABIs | 828 ABI4 and 28 ABI2 |
| Matching BLAS device pack | 655 gfx900 HSA images, exclusively ABI4 |
| CLI, bench, server isolated loader closure | PASS; private AMD/application dependencies plus explicit system ABI dependencies |
| CLI and server native `--version` | PASS, exit 0, pinned `7d58ebd`; eager native symbol binding enabled |
| CLI and server relocated launchers `--version` | PASS, exit 0, pinned `7d58ebd` |
| Bench application startup | NOT_RUN; upstream initializes backends before parsing `--version` |
| GPU workloads, inference, numerical correctness, benchmarks | NOT_RUN |

The current host has KFD, primary DRM and render nodes. The actual effective
UID is 1000, and the process has no read or write access to those nodes. The
startup command refuses root, any GPU node access or writable PCI BAR access.
It supplies empty HIP/ROCr visibility lists as an additional precaution; it
does not treat those environment variables as an OS security boundary.
No groups, node permissions or host configuration were changed.

Pinned upstream CLI/server version handling exits during argument parsing,
before `llama_backend_init`. `llama-bench` calls `ggml_backend_load_all` before
parsing its version option; running its version command would cross the
no-initialization boundary, so only its ELF loader closure was checked. No
`--list-devices`, model loading, server listening or GPU benchmark was run.

System ABI dependencies include the current host's glibc, libstdc++, GCC
support/OpenMP and OpenSSL libraries; hashes and selected paths appear in the
startup receipt. AMD, BLAS, LLVM and packaged compatibility libraries resolve
inside the relocated deployment. No unresolved symbols appeared during the
CLI/server native eager-binding startup. This establishes loader and early
process compatibility on this host, without establishing kernel dispatch or
future compatibility with another distribution.

The exported application archive was also verified and extracted into a fresh
private directory, `fresh archive extraction`, under actual real/effective UID
1000. Its three loader closures and CLI/server native and launcher versions
passed independently. This used an explicit package-local `runtime` symlink to
the already verified matching private runtime, preserving the 1GiB disk reserve.
No runtime was copied for this second check. See `hip-fresh-startup.json` for
that exact external dependency, archive digest and process identity.

```sh
python3 -m inference.hip_deployment fresh-startup \
  --archive /external/llama-hip-gfx900-relocated.tar.gz \
  --sha256 REVIEWED_APPLICATION_ARCHIVE_SHA256 \
  --runtime /external/verified-private-deployment/runtime \
  --destination '/external/fresh application extraction'
```

The current host reports Ubuntu 24.04.5 and glibc 2.39. A pristine Noble VM was
not created: that validation remains **NOT_RUN**. The pinned stock Noble HIP
package is `libamdhip64-5`, version `5.7.1-3`, while this build requires
`libamdhip64.so.7`, `libhipblas.so.3` and `librocblas.so.5`. The tested deployment
therefore requires the matching isolated TheRock runtime and does not claim
compatibility with stock Noble HIP5 alone. Current host system ABI hashes are
recorded without claiming a clean operating-system image.

Final preservation checks also rehashed all 3,324 original selected runtime
files, all 13 original application artifacts and the original Phase9 archive.
They match their retained pre-relocation baseline; see `hip-preservation.json`.

The full runtime deliberately contains other architectures and legacy ABI2
objects. The explicit-file audit does not inspect every inline offload section
in every host runtime ELF. Neither its gfx900 coverage nor llama's 143 native
objects proves numerical correctness or complete dependent dispatcher coverage.
The compatibility matrix therefore keeps physical GPU qualification pending.

Run the focused offline regressions with:

```sh
python3 -m unittest discover -s tests -p 'test_phase10_hip*.py' -v
```

These cover search-string preservation, current-directory removal, suffix
sharing, GNU version references, unsafe replacement paths, hardlinks, clean
launcher arguments/environment, no-GPU admission, paths with spaces, runtime
RECORD consistency, original notice bounds, manifest drift and runtime-free
artifact export. Benchmarks, host-driver changes and GPU execution remain
separate unperformed qualification levels.
