# Phase11 community integration and firmware performance engineering

Started from `c616d1c6aa5246b8f794d0a66cb0c833bfb6bb04` on the new `phase-11`
branch. All local/remote phase branches were enumerated; main remained the older
intentional baseline. No development branch was merged or history rewritten.
The immutable starting source passed its verification chain after directing
temporary tests to available external storage; the initial low-space failure and
replay are recorded in benchmarks/phase11/reconciliation.json. The phase remains
PARTIAL: software/compile/CPU/loader evidence does not replace MI25 validation.

## Delivered engineering

| Workstream | Actual implementation/evidence | Remaining limits |
|---|---|---|
| Community source | Separate pinned checkout0d2927a, gitlinks/fork observations, seven immutable OCI profiles, mechanism/license inventory | Historical mutable refs, entire fork deltas and image-to-source correspondence unknown |
| Native runtime | Actual base-layer downloads, matching selected6.4.4/7.2.1 library views and passive ELF closure | Partial images; initialization, JIT and GPU execution NOT_RUN; rootless host restrictions remain |
| Native kernels | Independent MXFP4 unpack, gfx900 compiler inspection and exhaustive CPU oracle | Not integrated into llama dispatcher; no GPU speedup claim |
| Firmware | Exhaustive three-ROM byte/semantic comparison and actual new GOP procedures | Electrical compatibility, physical display and firmware authentication remain unknown |
| Benchmarks | Separate PP512/PP2048/TG128/TG512 plans, raw evidence importer, controlled-confound and energy checks | No models/physical measurements; TTFT/concurrent throughput remain separate NOT_RUN paths |
| SDK/QA | Existing architecture extended, safety regressions and exact prior-artifact reuse | Experimental release; physical certification and independent Blot review outstanding |

See phase11-tasks.json for source/test/receipt references and acceptance criteria.
PHASE11_RUNTIME_AUDIT.md, PHASE11_FIRMWARE.md, PHASE11_BENCHMARKS.md and
PHASE11_DEPLOYMENT.md contain detailed findings and reproduction commands.

## Runtime and compiler findings

Both actual published llama HIP libraries contain125 recognized native gfx900
objects. All19 corresponding selected library hashes differ between versions;
equal sizes do not establish equivalence. The same exact MXFP4 symbol has248/249
instructions,12 permutes and16 signed byte multiplies in the two inspected
functions. No matrix-core instruction was observed in those functions.

Every selected rocBLAS kernel file was inspected. Version6.4.4 contains99 plain
ELF code objects. Version7.2.1 contains71 plain ELFs and28 CCOB-v3 Zstandard
containers; decoding those containers yields99 native gfx900 code objects in
total. The initial strict plain-ELF check rejected the28 containers correctly;
they were then decoded with the existing bounded parser, not accepted by name.
This establishes static architecture coverage for the selected files, not
algorithm selection, correctness or performance.

Embedded compiler metadata differs: the actual6.4.4 HIP library reports AMD
clang19/LLD19 at d366fa84f3fdcbd4b10847ebd5db572ae12a34fb;7.2.1 reports
clang22/LLD22 at f58b06dce1f9c15707c5f808fd002e18c2accf7e. These are observed
shipped labels, not independent proof of the complete compiler source/build.
The separate candidate primitive uses the preserved AMD clang23 source pin.

The new primitive compiles184→160 entry-kernel bytes and6→2 permutes, with8
VGPRs unchanged and no scratch. CPU validation checks65,536 nibble patterns,
327,680 packed values and4,096 signed-int8 products. This is a static/CPU result
only; smaller code does not establish faster model inference. No architectural
spoofing, native BF16/FP8 claim or invented tensor/dot hardware is involved.

## Performance attribution

Source A reports GPT-OSS20B38.95→87.74TG/s in a four-MI25 system, an uncontrolled
2.25x ratio. Its benchmark script intends one selected GPU for an11.27GiB model
by size threshold, but a mask/filename is not observed participation evidence.
The row cannot be called four-GPU throughput or single-GPU certification without
runtime logs. Compiler, libraries, build flags, source/image correspondence,
offload, context/cache, FA and synchronization must be controlled separately.
The selected MMVQ instruction counts do not explain the ratio by themselves.

Source B's20.99/61.57/64TG/s values remain owner-supplied community reports.
The fetched forum body is a bot challenge, not recovered benchmark text. Its
reported comparison changes firmware,100→170W,23/24→24/24 offload and clocks.
It cannot establish a firmware-only gain. The firmware contributor and toolbox
maintainer are separate sources. No numerical benchmark here is represented as
a VegaRevive physical measurement.

## Padded firmware result

The supplied1MiB ROM SHA-256 is
`f349ff60f39c98c62a6f89842bb9ca29231174b1a840f1af16811e89da831779`.
Its first256KiB differs from the older WX reference in149,108 bytes; all786,432
extension bytes are zero. It is a distinct HP/WX board variant with changed GOP,
board/subsystem identity, regulator ID, connector order and initialization data.
It must not be described as the original WX image with padding alone.

New GOP Supported lacks the old callback's display-object revision/zero-mask
exclusion; the retained mapper includes6860/6861. This is bounded static behavior,
not a proof of MI25 driver/display admission. The new PHY selector0 value matches
the MI25 reference's0x13600 while older WX has0x1b600; bit15 meaning remains
UNKNOWN. Seven100/150/170/200/230/250/300W research profiles are metadata only.
No ROM, signed component, voltage, clock, protection or physical hardware was
modified, and no firmware winner/flashable production image was selected.

## Deployment, QA and release

Selected6.4.4 and7.2.1 runtimes contain1,096,986,527 and1,213,905,304 bytes,
respectively. Their original layers, ordered overlays, payload hashes and exact
base ancestry are bound in deployment.json. Passive HIP closures pass19/21
dependencies; CLI/server/bench mapping also passes. A missing7.2.1 rocroller
provider and duplicate layer copies were resolved explicitly. Constructors,
full relocation, backend startup, kernels and physical performance remain NOT_RUN.

Private extraction handles bounded tar metadata, sparse rejection, source links,
hardlink identity and lower-layer deletions without touching originals. Rootless
Podman acquisition remains BLOCKED on this observed host: Podman is absent and
user namespace mapping is denied. No rootful fallback or security weakening was
used. No model weights or complete third-party runtime are distributed.

SDK0.11 preserves the verified Vulkan artifacts from the exact Phase10 SDK with
all original notices when the deleted temporary build checkout is unavailable.
This is explicit prior-artifact reuse, not a fabricated rebuild. Packaging and
final source/clean-extraction/CI receipts are recorded separately under
benchmarks/phase11. README/PROGRESS/CHANGELOG and the task ledger track the final
source commit and any later receipt-only delivery commit.

Next work is attended Stock qualification per card, physical HIP/Vulkan/BLAS
correctness, tiny inference, then measured model/offload/power comparisons and
two/three-card communication. Confirm the ASUS X99-A topology and exact CPU,
review each PSU/connector/thermal envelope, and retain one stock reference.
Full Triton/vLLM fork qualification, full-container startup, PyTorch GPU operators,
ComfyUI/video execution and production profiles remain unqualified.

The final local verification chain discovered426 unique tests:413 passed and13
skipped (isolated Torch and optional pinned UPP unavailable). Its Phase11 subset
passed101/101. Fresh extracted SDK verification discovered426 tests:387 passed
and39 skipped because restricted local ROMs, optional source checkouts and Torch
are absent; its Phase11 subset passed99 with2 restricted-ROM skips. Later phase
scripts repeat subsets and must not be added as unique tests. Exact log hashes
and reasons are in benchmarks/phase11/tests.json and sdk.json.

Hosted Linux offline/SDK replay, Windows collector/software-reference tests and
original MI25 catalog verification passed for cfd265d9df0e55f79cafa6bf61c67e3cf5a20f22.
See benchmarks/phase11/ci.json for run/job identities. The earlier Windows failures
and their fixes are retained in the QA report; no failed run is relabeled PASS.

The final artifact is external, not committed:
`/srv/host/apps/rea/vegarevive-phase11/VegaRevive-SDK-0.11.0-dev-cfd265d.tar.gz`.
It contains1,125 manifest members, is23,915,652 bytes and reproduces byte for byte.
SHA-256: `8412d9f9ae1fb1eb152f2ad33dcdebf1e0d9e26a0e7b1a6523466336ebc881b3`.
It binds implementation commit cfd265d; subsequent receipt-only commits document
its delivery without claiming that the archive contains its own future receipt.
No community runtime layers, original ROMs, model weights or credentials ship.
