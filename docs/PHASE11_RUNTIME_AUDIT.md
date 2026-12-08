# Phase 11 community runtime audit

The community recipes build native gfx900 paths; they do more than relax a
device whitelist. This audit also found dependency-check relaxations, target
admission edits, and an attention tile reduction. Those mechanisms have different
effects and do not establish complete application correctness. GPU execution and
throughput validation remain **NOT_RUN**.

The checked receipt is `benchmarks/phase11/runtime-audit.json`. Large downloaded
sources, image layers, selected objects, and disassembly remain outside Git under
`/srv/host/apps/rea/vegarevive-phase11/runtime-audit`. No community implementation
was imported into this repository. The added MXFP4 primitive is independently
expressed integer arithmetic with a scalar mathematical oracle.

## Source identity and licensing boundaries

The community checkout is
[`kyuz0/mi25-gfx900-ai-toolboxes`](https://github.com/kyuz0/mi25-gfx900-ai-toolboxes/tree/0d2927aeaa88b015471d2cb3c6879c17ee30d774)
at `0d2927aeaa88b015471d2cb3c6879c17ee30d774`. Its llama.cpp gitlink is upstream
`c08d28d08871715fd68accffaeeb76ddcaede658`, different from VegaRevive's existing
`7d58ebd90fb169f49ef5c55c953ef8c8e1413096` model lock. Recipe identity does not
prove that an image was built from the recipe: image-to-source correspondence is
still unknown.

The bounded root search found no LICENSE, COPYING, or NOTICE file. Nested licenses
do not establish license terms for the whole community repository. The retained
upstream llama.cpp LICENSE at its exact source pin is MIT. Retained vLLM,
flash-attention, PyTorch, rocBLAS, Tensile, and RCCL license files are identified
by their acquisition URLs, revision and hash in the receipt; their presence is
not clearance of the complete images or their dependencies. An earlier Triton
LICENSE URL at an unresolved revision and three fork comparison URLs returned
HTTP 404. A focused refresh resolved the current Triton branch to
`82957a511217fdfefea434c05ee2c21aa78622ac`, acquired its MIT LICENSE, and compared
that commit to parent `b9e30e974a40501d560602303522195a801b0c5d`. The earlier
failures remain in the ledger. That successful one-commit comparison is narrower
than a full-fork audit.

## What each recipe changes

| Component | Observed mechanism | Evidence in the pinned community tree |
| --- | --- | --- |
| rocBLAS/Tensile | Rebuild matching ROCm tags for gfx900, using local Tensile | `rocm/rocm.Dockerfile`: `rmake.py --architecture`, `--test_local_path` |
| RCCL | Rebuild matching ROCm tag with gfx900 target | `rocm/rocm.Dockerfile`: `install.sh --amdgpu_targets` |
| PyTorch | HIPify and build wheel with `PYTORCH_ROCM_ARCH=gfx900`; bundled flash/memory-efficient attention disabled | `pytorch/torch.Dockerfile` |
| llama.cpp | Build upstream gitlink with HIP, dynamic CPU variants and `AMDGPU_TARGETS=gfx900` | `llama.cpp/toolbox.llama.Dockerfile` |
| Triton local patch | Introduce VEGA10 classification for gfx900/gfx902, wave64 handling and direct-to-LDS policy | `vllm/build-context/patch/ai-infos_triton-gfx906/v3.6.0+gfx906.patch` |
| vLLM local patch | Relax torch exact version and amdsmi upper bound | `vllm/build-context/patch/ai-infos_vllm-gfx906-mobydick/2abb7c4b.patch` |
| vLLM Dockerfile | Admit gfx900 beside gfx906 in CMake strings; reduce prefix-prefill `BLOCK_M` from 128 to 64 | `vllm/toolbox.vllm.Dockerfile` |

The vLLM preset selects `ai-infos/vllm-gfx906-mobydick` at
`2abb7c4b0c71e4fdcd93e98dbe3d0240d20cd5a8`, Triton branch
`v3.6.0+gfx906`, and flash-attention branch `gfx906/v2.8.3.x` with requested
commit `0ac8e77`. GitHub repository metadata identifies their upstream parents
as vllm-project/vllm, triton-lang/triton, and Dao-AILab/flash-attention.
The requested flash-attention abbreviated commit resolves to
`0ac8e77b2a6cf773ecf17bc486e1a11fe1e066e0`. Its exact tip commit reduces the
fallback prefill `BLOCK_N` from 64 to 16 and `waves_per_eu` from 2 to 1, retaining
`BLOCK_M=64`. The exact vLLM tip commit adds Gemma3 FP16 clamps and removes
Gemma3 from an unsupported-FP16 model list. These tip commits are not the entire
fork deltas. Triton's currently resolved branch tip adds VEGA20/gfx906 handling;
the additional community patch adds VEGA10/gfx900. A branch name is mutable, and
the original image build's Triton branch resolution is unknown. The local
Triton patch does not add matrix hardware to gfx900. The prefill edit changes a
tile, while its generated LDS allocation and runtime correctness remain
unmeasured.

## Actual image libraries and matching MXFP4 function

The actual selected 6.4.4 and 7.2.1 llama library sets have 19 matching filenames.
Rehashing all 38 files found **zero identical library hashes**. This includes CPU
variants, base libraries and libllama; equal file sizes do not prove equivalence.
The respective `libggml-hip.so` SHA-256 values are
`687e9dba9cc7e448fd1a7974d6e1d13f052d464445a24841395ea2e74ca18013` and
`7f94ce02de8990b04d578a161b6d85f13b729b751b40237a44fbc93bb54d4d00`.
Each contains 125 recognized explicit native gfx900 HSA code objects. Comparing
code-object digest multisets, without relying on ordering, found no overlap.
Different bytes do not establish different numerical behavior.

The selected MXFP4 `mul_mat_vec_q<(ggml_type)39,1,false,false>` function is aligned
by its **exact same mangled symbol** in both objects, independently of its object
index or address. Repeated disassembly found 248 versus 249 instructions, with
12 `v_perm_b32` and 16 `v_mul_i32_i24_sdwa` in each. No scratch or MFMA/WMMA
instruction appeared in that selected function. This bounded comparison does
not align every function in either image.

The pinned upstream source calls a 16-entry signed doubled-E2M1 lookup twice in
the MXFP4 dot path. Its gfx900 dot-product helper expands four signed-byte
products into integer multiplies/adds, while gfx906/CDNA paths can use dot
instructions. The observed selected ISA is consistent with that source path;
it does not prove the published binary's source correspondence.

## Independent native unpack experiment

`kernels/mxfp4_unpack.h` shares the exact integer implementation between an
OpenCL gfx900 compile and a C++ CPU harness. An eight-entry magnitude lookup plus
packed sign arithmetic replaces the signed sixteen-entry lookup. The sign
arithmetic preserves negative zero and prevents carries between adjacent bytes.
No community implementation is copied. This is a candidate primitive; it is
not integrated into a llama.cpp dispatcher or model inference path.

| Compiled entry kernel | Bytes | `v_perm_b32` | VGPRs | Scratch bytes/workitem |
| --- | ---: | ---: | ---: | ---: |
| Signed table baseline | 184 | 6 | 8 | 0 |
| Magnitude plus sign arithmetic | 160 | 2 | 8 | 0 |

The compiler was the already acquired AMD clang 23 git
`0bace1908348b840e6aa1b4b6e12151dae208158`, not either image's compiler.
Both emitted gfx900 relocatable ELF objects; a relocatable object is not a linked
HSA executable. Counts cover the entry kernels and exclude Clang's additional
OpenCL helper functions. A separate host C++ build exhaustively checked all
65,536 four-lane nibble patterns, performing 327,680 packed checks including
ignored-nibble backgrounds, and 4,096 signed-int8 product checks. All passed.
This validates integer unpacking; it does not validate E8M0 scales, floating point
accumulation, dispatch, alignment, a complete model, or on-device behavior.
The smaller code and fewer permutes are static observations, **not a measured
GPU speedup**. No throughput multiplier is assigned to this experiment.

## Startup and benchmark evidence boundaries

At the pinned source, `common_params_parse` calls
`common_params_parser_init`, which calls `ggml_backend_load_all()` before the
`--version` handler. This affects both CLI and server. `llama-bench` also loads all
backends before parsing arguments. Consequently, full-backend `--version` or
`--help` execution cannot be assumed to avoid GPU initialization. The source
path was inspected without executing those tools. Passive ELF loader checks and
any separately isolated CPU-only probe must report their narrower scope.

The pinned benchmark JSON emits KV types as `type_k`/`type_v` strings, split mode
as `none`/`layer`/`row`, and `tensor_split` as slash-separated weights with two
decimal places. An all-zero tensor split becomes `"0.00"`; it does not prove GPU
count or placement. It emits `n_prompt`, `n_gen`, `n_depth`; requested context is
their sum in this source. It does not emit a direct `n_ctx` field. Sources and
hashes are retained in `startup-acquisitions.json`.

The reported GPT-OSS result of 38.95 to 87.74 tokens/s is about 2.25 times, but
the current audit does not establish matched GPU count, placements, source build,
compiler, model identity, cache precision, or workload for those two rows. It
cannot attribute that difference solely to ROCm or this unpack experiment.

## Reproduction and validation

```sh
python3 -m rocm.community_audit source --community EXTERNAL_COMMUNITY_CHECKOUT --sources EXTERNAL_RETAINED_SOURCES
python3 -m rocm.community_audit compare-libraries --older EXTERNAL_LLAMA_6_4_4_LIBRARIES --newer EXTERNAL_LLAMA_7_2_1_LIBRARIES
python3 -m rocm.community_audit kernel --compiler EXISTING_AMD_CLANG --host-compiler /usr/bin/c++ --output NEW_EXTERNAL_OUTPUT_DIRECTORY
python3 -m unittest tests.test_phase11_audit -v
```

The audit module rejects a changed community source pin or modified tracked
tree, verifies successful retained acquisition hashes, and preserves failed
acquisition boundaries. The kernel command writes to a new external directory
and records compiler/source/artifact hashes and exact command arguments. The
six audit tests passed; the actual compiler experiment and actual image library
comparison separately passed. Overall source-tree test counts are reported by
the main Phase 11 verification, not inferred from these six component tests.
