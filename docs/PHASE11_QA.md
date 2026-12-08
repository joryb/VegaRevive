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
