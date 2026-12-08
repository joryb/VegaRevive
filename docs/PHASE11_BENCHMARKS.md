# Phase 11 community benchmark protocol

`python3 -m benchmarks.community` prepares commands, imports already captured
llama-bench JSON, and compares declared controls. It does not execute a binary,
initialize a backend, download a model, change a power limit, or grant GPU
admission. Even `llama-bench --help` can initialize GPU backends; capture help and
build receipts only through the existing admitted supervisor on a suitable host.
No phase 11 GPU performance or energy result is claimed by this protocol.

The reviewed community source is commit
`0d2927aeaa88b015471d2cb3c6879c17ee30d774`, especially
`llama.cpp/benchmark/run_benchmarks.sh` and `generate_results.json.py`. Its model
size thresholds select one through four HIP indices and label filenames
`__single`, `__dual`, `__triple`, or `__quad`. Those labels and allocated memory
cannot establish how many physical GPUs participated. Its runtime/FA/context
variants also change several controls together. Preserve that material as
community evidence, with its original context; do not convert it into a firmware
speedup, independently verified measurement, or current hardware qualification.

## Exact workloads and execution boundary

| Label | Prompt tokens | Generated tokens | Reported throughput |
| --- | ---: | ---: | --- |
| PP512 | 512 | 0 | Prompt processing tokens/s |
| PP2048 | 2048 | 0 | Prompt processing tokens/s |
| TG128 | 0 | 128 | Single sequence generation tokens/s |
| TG512 | 0 | 512 | Single sequence generation tokens/s |

Each planned command sets both `-p` and `-n`, `-d 0`, JSON output, 3–50 measured
repetitions (default five), thread count, batch, microbatch, requested GPU layers,
FA, K/V precision, split mode, and explicit backend device names and tensor
weights when GPUs are selected. It keeps the upstream warmup enabled. The
producer must verify that the captured help for the exact binary supports these
flags. Older `-fa 0/1` and newer `-fa on/off` syntax, plus device-list separator,
are explicit provenance fields; their selection does not execute help here.

These are offline argv arrays. A caller must use the existing BDF bound attended
supervisor and its device fingerprint/admission checks before execution. HIP
visibility indices are local to the selected runtime; a number such as `0` is not
a persistent physical identity. No CPU fallback counts as a GPU result. Preserve
stdout JSON and stderr/offload logs separately. Combine the four raw JSON row
arrays into one array without rewriting their fields before importing it; missing,
duplicate, combined PP+TG, or altered-size workloads fail import.

Typical offline operations (input files come from an operator-reviewed run):

```bash
python3 -m benchmarks.community plan provenance.json --binary /absolute/llama-bench --model /absolute/model.gguf
python3 -m benchmarks.community import provenance.json raw-four-workloads.json
python3 -m benchmarks.community import provenance.json raw-four-workloads.json --power-trace power.json --windows windows.json
python3 -m benchmarks.community compare imported-A.json imported-B.json --factor runtime
```

## Provenance contract

All provenance is a declaration bound by hashes, not independent authentication
of the machine or measurement. JSON inputs are bounded regular nonsymlink files;
duplicate keys, nonfinite numbers and overflow are rejected.

| Object | Required evidence |
| --- | --- |
| Model | Repository and exact 40-hex revision, quantization, ordered complete shard inventory with basename/byte size/SHA-256, model-specific license metadata hash and `OPERATOR_REVIEWED` license disposition. First inventory entry is the loader file. |
| Build | Full llama commit, exact executable/compiler hashes, compiler version, build flag list, build receipt hash, captured help hash, explicit FA and device-list syntax. |
| Runtime | Version and manifest SHA-256, immutable `sha256:` image digest or explicit null for a native install. The manifest should inventory the exact loaded libraries and configuration. |
| Host | Board, CPU, installed RAM, kernel, AMDGPU driver and topology capture hash. |
| Configuration | Threads, batch/microbatch, requested GPU layers, FA, K/V types, split mode and one positive tensor weight for each selected device. |
| Device | Native `gfx900`, full PCI BDF, runtime name/index, fingerprint hash, BDF-binding receipt hash, exact firmware image hash, and Stock/Pro/Hybrid/Universal foundation. One through four devices for a GPU run; none for CPU. |
| Offload | Captured log hash, observed layer count, and any available per-device model-byte observations with trace hashes. Positive layers reject declared CPU fallback; they do not prove every selected GPU ran kernels. |
| Power | Policy hash, explicit measurement scope, and canonical trace hash or explicit unavailable/null. |

The adapter was checked against the captured c08d28d llama-bench source (SHA-256
`7ee8b064338437ed9044c1069a46f60d15d5816d1eb282fb60ad9f815ed5e624`).
The importer cross-checks the raw row's build commit prefix, model basename,
requested layers, threads, batch/microbatch, FA, K/V types, split mode, zero depth,
KV offload flag, selected runtime names and rounded tensor split against the declaration, then
recomputes throughput from `samples_ns`. Basename matching alone does not prove
model-byte identity; retain the original model hashes and supervisor receipt.
The pinned producer prints float32 tensor weights to two decimals, using `/`
regardless of CLI syntax; the importer checks that representation without
inventing extra precision or inferring GPU count from its last positive element.
Unmodeled producer controls such as CPU mask/polling, CPU MoE, main GPU, mmap,
direct I/O and tensor-buffer overrides are retained and compared as controls when
present. Raw backend registry names are recorded; they establish backend
registration, not kernel execution. `control_evidence` separates raw cross-checks
from declaration-only artifact, BDF, firmware and power bindings.
Other exact controls remain bound provenance declarations and must be checked
against the execution receipt by a reviewer. No inference of a missing value from
an upstream filename, marketing label, or model-size heuristic is permitted.

## Throughput and uncertainty

For each repetition, tokens/s is the workload token count divided by that
repetition's duration. The output exposes the arithmetic mean of repetition
rates, median, sample standard deviation, all rates/durations, and pooled
tokens/s (`total tokens / total measured seconds`). These statistics have distinct
meanings; the importer does not reuse or silently reinterpret upstream summary
rates. PP and TG are distinct metrics. Neither is aggregate serving throughput,
concurrent client throughput, end-to-end request latency, correctness, TTFT, or
quality. TTFT and concurrent aggregate throughput are explicitly **NOT_RUN** by
this protocol. `inference.benchmark` has an existing sequential streamed small-model
collector with first-content latency and server timings; it does not supply a
concurrent serving workload here, and its native HIP branch is blocked. A separate
admitted server/stream collector and concurrency protocol remain necessary for
those metrics. No TG number is substituted for them.

The community's reported four-GPU host describes the host inventory. Its
under-15,000,000,000-byte model branch requests only HIP index 0; that is one-GPU
intent on a larger host, with actual participation still unverified.

Internal repetitions share one run/host and cannot stand in for
independent host or firmware trials. Randomize or alternate treatment order,
retain independent repeats and thermal/clock state, and verify correctness before
using any speed ratio.

Comparisons require all four workloads and one explicit treatment:
`runtime`, `compiler`, `llama_revision`, `flash_attention`, `offload`,
`power_policy`, or `firmware`. Changed model, board, host topology, kernel,
firmware/BDF identity, compiler, build flags and other non-treatment controls
appear as confounds. Compiler/llama treatments may change their bound executable,
help and build receipts; other unexplained executable changes remain confounds.
Firmware treatments preserve BDF and hardware fingerprint. Changed model identity
suppresses ratios. Results are descriptive and always set
`causal_speedup_established=false`; matched declarations are insufficient for a
causal performance claim.

## Power and energy

Power scopes are `UNAVAILABLE`, `GPU_PACKAGE_SENSOR_ESTIMATE`, or
`WALL_SYSTEM_METER`. GPU package telemetry uses the existing sampler's observed
BDF/fingerprint, `power1_average` or `power1_input`, micro-watt units, and shared
host monotonic clock. It is not total-board, system or wall power. A wall meter
must have its own explicit same-clock aligned trace and retains its separate
scope. Different scopes must not be compared as equivalent energy measurements.

Windows are an object keyed by workload, with one `[start,end]` pair per measured
repetition. Only fully bracketed, strictly ordered samples are integrated by the
trapezoidal rule. A missing sensor value, unmatched fingerprint, missing boundary,
or gap over the declared `max_gap_seconds` yields unavailable energy (or rejects
an invalid binding); it never becomes zero or interpolates across a long gap.
All selected BDF traces are required for GPU-package totals. Joules/token uses
that workload's tokens per repetition. Keep the external timing window explicit:
it can include host overhead and is not an isolated hardware kernel interval.
Hardware sensor timestamps remain unavailable unless independently collected;
software sampling time must not be relabeled as one.

`benchmarks/phase11/benchmark-protocol.json` records these required work sizes and
unmeasured status. No fabricated model hash, throughput or power value is shipped
as a real benchmark result.
