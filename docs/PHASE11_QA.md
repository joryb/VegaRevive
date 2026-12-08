# Phase 11 runtime and benchmark security review

This review covers `rocm/oci.py`, `rocm/community.py`, and
`benchmarks/community.py`. The immutable image lock and retained selected ELF
artifacts establish identity and permit inspection. They do not establish a
usable full runtime, successful GPU execution, correctness, production admission,
or firmware performance.

## Confirmed defects repaired

| Defect | Repair | Regression evidence |
| --- | --- | --- |
| Rootless pull inherited caller proxy, remote Podman and credential/config variables. | Use an explicit environment; `--remote=false`; private `CONTAINERS_CONF`, registries/storage config, XDG config/data/runtime, Docker config, empty registry auth and temporary directory. Preserve the real `HOME`. | Real local child process observes private paths, absent fixture remote/proxy variables, preserved HOME and 0600 auth. |
| A Popen failure happened outside failure journaling. | Create the private log first and spawn inside the journal's try/finally. Retain the error, null exit code and log digest. | A genuinely missing local executable produces a FAIL journal. |
| A parent could exit before a descendant and leave that process holding output open. | Terminate the owned process group with TERM then KILL even after parent exit; close stdout on completion. | A real local parent spawns a sleeping descendant and exits; supervisor returns promptly and the descendant is stopped. |
| Polling log size allowed excessive output growth; a proposed `RLIMIT_FSIZE` would also cap every image storage file. | Capture stdout/stderr through a pipe and write at most 4 MiB before terminating. Poll reserve/time independently. | A real local stdout flood is stopped at exactly 4 MiB and journaled FAIL. No image-file size limit is imposed. |
| tarfile consumed PAX/longname bodies before ordinary member-size accounting. | Count the entire expanded stream; precheck extension sizes, cap nested extensions, reject sparse entries and bound members/paths/count. | Forged GiB PAX/global-PAX/GNU-longname headers fail before body reads; compressed unselected expansion, nested metadata, native/PAX sparse maps and large-member regressions fail closed. |
| Extraction checked available space only at startup. | Recheck reserve before each acquired/extracted payload write. | Real multi-chunk ELF extraction stops when mocked free-space observation falls below reserve; only the first admitted chunk exists. |
| ELF header read opened a file without a context manager. | Read the header in a context manager. | Targeted suite passes with `ResourceWarning` treated as errors. |

`oci.safe_members` is a reusable context-managed iterator over `(archive, member)`.
It never extracts or follows links. Callers must select regular names explicitly,
read a selected payload before advancing, and enforce output/disk bounds on their
own writes. Default budgets are 2 GiB expanded stream, 512 MiB per member,
64 KiB PAX metadata, 4096-byte GNU longname, 16 nested extensions and 50,000
members. An explicitly admitted larger runtime-layer inspection may pass larger
expanded/member budgets while retaining bounded metadata and output writes.

## Evidence levels and remaining limits

The review regressions execute local harness processes and construct hostile tar
streams. They are real process/stream behavior tests, not a claim that Podman,
the downloaded runtime, or GPUs executed. Registry response fixtures validate
identity and request isolation; actual retained OCI evidence is documented by the
acquisition/runtime work separately. Benchmark fixtures are synthetic and carry
no hardware performance claim.

The rootless pull path is implemented but unsupported on this observed host:
Podman is absent and both tested user-namespace paths fail uid-map permission
checks. No global installation, weakened host security setting, rootful daemon,
or Docker fallback is admitted. `version-plan` is an offline sandbox argv/env
preview only. Native binaries may load backends before parsing `--version` or
`--help`; a preview must not be treated as permission to run them on the host.

Reserve checks are periodic observations (250 ms for pulls and per payload chunk
for extraction), not filesystem quotas. An external writer or a fast Podman
storage operation can consume space between observations. The initial four-times
compressed-size estimate is planning guidance, not a proof of expansion size.
A future full rootfs assembler needs separate whiteout/link/rootfs policy;
selective extraction deliberately supplies none. Process-group cleanup controls
the supervisor's normal group and is not a sandbox for a malicious executable
that creates a new session. Pulled image entrypoints and package scripts are
never executed by acquisition.

Imported benchmark declarations cannot authenticate where a timing was measured.
GPU selection, layer count and allocation do not establish per-GPU kernel
participation. Throughput does not establish numerical correctness. Energy gaps
stay null; no wall-power or multi-GPU speedup claim is inferred.

## Validation

Targeted command:

```bash
python3 -W error::ResourceWarning -m unittest tests.test_phase11_runtime_review tests.test_phase11_runtime tests.test_phase11_benchmarks -v
```

Reviewed tree result: **28 tests passed**: 10 runtime security regressions,
8 existing runtime boundary tests, and 10 benchmark contract tests. This is a
component-test result. The combined runtime-layer integration command additionally
including `tests.test_phase11_runtime_layers` passed **43 tests**. Final-tree
integration and independent review remain separate
checks. No GPU execution or native hardware qualification was performed by this
review.

## Independent passive-loader review

`rocm/community_loader.py` now binds application and library artifact directories
to their retained `layer.tar.gz` files at exact locked llama-image layer indices
9 and 10. It verifies the compressed blobs' SHA-256 and size, scans their bounded
streams, and hashes each original ELF payload. `ARTIFACTS.json` cannot authorize
a modified file. Every copied ELF carries its original member path, layer
identity and payload binding. Identical basename duplicates across these two
published layers are retained as multiple source bindings and copied once;
different original bytes fail. Existing SONAME aliases are accepted only when
the relocated ELF bytes match. Original files are rehashed after probing.

The runtime receipt must be a bounded regular nonsymlink file, have the exact
ordered ROCm base layers, and match the selected llama image's prefix. Runtime
paths are canonical and relative. A runtime alias must resolve to a verified
manifest regular file. Every private provider selected by the loader must match
the recorded runtime or relocated application inventory and digest; an extra
unrecorded private library cannot silently pass. AMD/ROCm and llama/ggml providers
must remain private. Other admitted host ABI libraries resolve under `/usr/lib`.
The retained staging manifest is a local operator receipt, not independent
cryptographic authentication of a runtime measurement.

Only root-owned, non-writable system readelf and ld.so are used, with explicit
environments and no inherited LD_PRELOAD/LD_AUDIT flags. System inspector stdout
and stderr are each limited to 1 MiB while reading, with timeouts and process-group
cleanup. The application probes are exclusively `ld.so --list`; neither version,
help nor backend initialization is invoked. Loader tracing still parses and maps
third-party ELF metadata. It is not a general malicious-ELF sandbox, a claim about
every possible IFUNC resolver, or validation of relocations, constructors, JIT,
GPU dispatch, correctness or application startup.

Preflight binding failures create no output workspace. Failures after creating a
new workspace preserve `FAILED.json` and available bounded loader diagnostics,
without writing `PROBE.json`. Existing output workspaces are never reused.

The additional loader suite passed **15 tests**. Tar byte binding and hashing are
real; ELF parser/loader responses in policy regressions are fixtures. Separate
local process harnesses verify output-limit and timeout behavior. Actual published
runtime loader receipts are produced by the runtime validation work separately.
The latest combined command over loader, runtime review, runtime, benchmark and
runtime-layer suites passed **65 tests** (15 + 10 + 8 + 10 + 22), with
`ResourceWarning` treated as errors. The existing phase 10 HIP suite separately
passed **14 tests**, retaining its original four default required loader edges.

## SDK artifact reuse review

The SDK may reuse permitted Vulkan artifacts only from the exact size/SHA-bound
previous Phase10 archive. Source/model commit binding, every selected member's
mode/size/hash, flat path allowlists and original license notices are checked.
Symlinks, FIFOs, unknown/nested payloads, missing notices and changed archives are
rejected. The original archive is never rewritten. Ten dedicated regressions
cover these boundaries; this records reuse, not a new compilation. Final full
suite and release replay results are recorded separately in benchmarks/phase11.

The kernel-carrier inventory checks manifest-bound contents and distinguishes
plain ELF from bounded CCOB decompression; every decoded object must target
native gfx900. Neither a filename nor a compressed magic value suffices.

## Hosted Windows regression

The first Phase11 Windows job failed on the offline comparator's import of the
Linux-only `pwd` module through control.admission. The comparator now reuses the
existing bounded offline reader from firmware.smu_commands, preserving regular
file, symlink, size, identity and changed-during-read checks. The shared reader
opens in binary mode explicitly on Windows. Added regressions reject empty/special
inputs, preserve CRLF/0x1a bytes and import the comparator with Linux account and
admission modules deliberately unavailable. Live admission code is unchanged.
The failed hosted run remains evidence; subsequent CI is recorded separately.

The next Windows run passed all offline firmware tests but exposed two Unix-only
benchmark fixtures: slash-rooted paths and unconditional os.mkfifo. Plans still
require native absolute paths; fixtures now construct native absolute paths.
The POSIX FIFO regression is an independently skipped Windows test rather than
skipping the shared JSON/symlink checks. Benchmark JSON now also opens explicitly
in binary mode and its digest must preserve exact CRLF bytes on Windows. The
failed run48166129957 and local corrected regression log are retained.

## Final reproduction handoff

```sh
bash scripts/verify-phase11.sh
python3 -m sdk.bundle verify /PATH/VegaRevive-SDK-0.11.0-dev-cfd265d.tar.gz
python3 -m sdk.bundle stage /PATH/VegaRevive-SDK-0.11.0-dev-cfd265d.tar.gz /NEW/SDK
cd /NEW/SDK
bash scripts/verify-phase11.sh
```

The final SDK SHA-256 is
`8412d9f9ae1fb1eb152f2ad33dcdebf1e0d9e26a0e7b1a6523466336ebc881b3`.
Check sdk.json for exact source commit and original/replay artifact locations.
Local final discovery426:413 PASS,13 skips; Phase11 subset101 PASS. Extracted SDK
426:387 PASS,39 skips; Phase11 subset99 PASS,2 restricted-ROM skips. These are
unittest discovery counts; phase scripts also replay subsets. Hosted Linux and
Windows jobs plus the separate original catalog check passed for cfd265d; exact
run IDs are retained in ci.json. The Windows-only POSIX FIFO fixture is explicitly
skipped; shared JSON/symlink and CRLF digest checks execute there.

Independent reviewers should reproduce library/kernel inventories from pinned
layers rather than trusting names or manifest assertions, check raw decompilation
addresses/evidence hashes, and verify that no imported/CPU/loader result authorizes
hardware controls or certifies community benchmark figures. Full fork/license
clearance, rootless runtime startup and physical MI25 execution remain unresolved.
