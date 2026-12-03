# VegaRevive Phase 4

[Coverage matrix](phase4-coverage.json) · [Baseline](../benchmarks/phase4/baseline.json)

## Native compute

Use the existing Noble HIP profile for the Stock correctness and BLAS
baseline. Use the isolated TheRock profile for PyTorch eager operators.
The profiles carry different package combinations and separate prefixes.

```sh
./install.sh --stage-hip /path/to/hip-lab --with-hipblas
python3 -m rocm.torch_lab fetch /path/to/wheels
python3 -m rocm.torch_lab stage /path/to/wheels /path/to/torch-lab
python3 -m rocm.torch_lab verify /path/to/torch-lab
```

The Phase 4 TheRock audit validates each explicit KPAK frame and loose
AMDGPU code-object payload from the locked eager wheels. It inspects
their ELF headers and decodes compressed Clang offload bundles. For
KPAK, it records the compressed frame digest and links its ordinal to
the declared originating library. 1,129 objects were inspected, with
1,102 linked gfx900 HSA headers. Twenty-eight rocBLAS .co bundles
required decompression before classifying their architecture. The
optional host ELF pass records dynamic dependencies and offload sections
in selected libraries. Torch, rocBLAS, rocFFT, rocRAND and RCCL have
matching explicit gfx900 objects. MIOpen and hipBLASLt host libraries
were found, and no matching explicit gfx900 pack entry was proven. HIP
and hipBLAS wrapper dispatch, MIOpen JIT, OpenCL and multi-GPU behavior
still need their own runtime checks. The host audit covers selected
libraries. The object pass covers the named locked archives.
[Inventory summary](../benchmarks/phase4/gfx900-package-inventory-summary.json)

```sh
python3 -m venv /path/to/inventory-env
/path/to/inventory-env/bin/pip install --require-hashes --no-deps -r rocm/requirements-inventory.txt
/path/to/inventory-env/bin/python -m rocm.inventory /path/to/wheels \
  --site-packages /path/to/torch-lab/eager/lib/python3.12/site-packages
```

The optional pinned Triton wheel resolved the candidate's one missing
declared dependency. `pip check` and the CPU eager probes passed with
it present. Offline compilation deliberately used the native gfx900
target and Wave64. Both add and dot failed during AMD MLIR lowering
with `unsupported target: 'gfx900'`. Both passed for gfx942 control,
and its dot emitted `v_mfma_f32_16x16x16_f16`. This isolates a backend
target gate even for elementwise code. The control dot demonstrates
the matrix path selected for that target. Current VegaRevive operators
use explicit eager backends and keep logs of dtype, device and fallback
selection. Triton remains optional for research.
[Triton wheel lock](../rocm/therock-triton-lock.json) · [Compiler results](../benchmarks/phase4/triton-compile.json) · [Resolved dependencies](../benchmarks/phase4/torch-dependency-check.json)

```sh
python3 -m rocm.torch_lab add-triton /path/to/torch-lab /path/to/pinned-triton.whl
kernels/build-gfx900-ops.sh /path/to/hip-lab /path/to/new-operator-build
```

The native HIP probe compiles packed FP16 addition and Q4 nibble
dequantization using Clang 17. The emitted code includes
`v_pk_add_f16` and `v_bfe_u32`. Its executable directly checks the
selected HIP BDF and `gfx900` target before dispatch. In addition to
the base vector and BLAS checks, use the independent packed-half and
Q4 correctness probe once cooling and device access have been verified.
[Native compilation](../benchmarks/phase4/native-ops.json)

## SDK archive

The 0.4.0 development archive stages into a new user directory and
carries a Git commit, per-member SHA-256, manifests and engineering
tools. Optional packaging includes the native operator executable and
code object, plus the MIT-licensed pinned llama.cpp Vulkan executables,
runtime libraries and notices. Ubuntu supplies its normal system
libraries and Vulkan drivers. Vendor ROCm packages, PyTorch wheels and
model weights are acquired through pinned plans. The SDK status is
`EXPERIMENTAL`, with hardware certification `NOT_RUN`.

```sh
python3 -m sdk.bundle plan
python3 -m sdk.bundle package /path/to/vega-sdk.tar.gz \
  --native-ops /path/to/native-ops --llama-build /path/to/llama-vulkan
python3 -m sdk.bundle verify /path/to/vega-sdk.tar.gz
python3 -m sdk.bundle stage /path/to/vega-sdk.tar.gz /path/to/new-sdk
cd /path/to/new-sdk
./diagnose.sh
export LD_LIBRARY_PATH="$PWD/bin/llama"
bin/llama/llama-server --version
```

The packager requires a clean checkout. The verifier rejects unsafe
paths, aliases and wrong digests. Confirm the archive SHA-256 before
transport. The scoped uninstaller verifies the staged files against
this archive and preserves modified files.

```sh
python3 -m sdk.bundle uninstall /path/to/vega-sdk.tar.gz /path/to/staged-sdk --confirm-delete
```

Use mounted storage outside the checkout for compiler, cache and wheel
workspaces. The SDK archive is small relative to its isolated runtime
installations. The eager PyTorch install plus cache requires about
8 GiB free. Budget additional space for the 407 MiB Triton wheel and
its extraction. Noble HIP/BLAS staging and the SDK packager enforce
disk reserves. Preserve caches and verified outputs for replay.

## Qualification

```sh
python3 -m validation.qualify discover
python3 -m validation.topology
python3 -m validation.qualify run A "$BDF" qualification.json
```

Use the established VR-H01 and VR-H02 procedure to record the Stock
identity and separately acquired SPI reads. In the following example,
set the environment variables to the operator's reviewed thresholds
and paths. A physical run requires the attending operator, the
matching original ROM, a bound baseline and external tachometer.

```sh
watch_args=(--attended --baseline "$BASELINE" --original "$ORIGINAL_SPI"
            --tach "$EXTERNAL_TACH" --min-rpm "$MIN_RPM" --max-temp "$MAX_TEMP_MC")
python3 -m validation.qualify run B "$BDF" qualification.json "${watch_args[@]}" \
  --hip-index "$HIP_INDEX" --hip-lab "$HIP_LAB"
python3 -m validation.qualify run C "$BDF" qualification.json "${watch_args[@]}"
python3 -m validation.qualify run D "$BDF" qualification.json "${watch_args[@]}" \
  --hip-index "$HIP_INDEX" --torch-lab "$TORCH_LAB"
python3 -m validation.qualify run E "$BDF" qualification.json "${watch_args[@]}"
```

`HIP_LAB` for B/C should come from `--with-hipblas`. B executes
all included correctness checks and C admits separate SGEMM evidence
from that exact result. D admits five named device-bound PyTorch
checks. E uses the exact Vulkan BDF. Monitors sample temperature,
tachometer and power and can stop the whole process group. A rerun
invalidates dependent evidence. Stages F–L remain explicitly gated
while additional runner and physical qualifications are pending.
[Original hardware and recovery queue](HARDWARE_VALIDATION.md)

## Media and firmware

The video memory planner reports a per-phase estimate for explicit text
encoder, transformer and VAE placements. Its assumptions include
backend attention chunking, released prior phases and separate host
staging. The FFmpeg fixture verifies and checkpoints two local CPU test
clips, then validates a 24-frame assembly. Model downloads, full GPU
generation, interpolation and audio are independent tasks.
[CPU timeline](../benchmarks/phase4/video-cpu-timeline.json)

Firmware investigation remains offline. The synthetic and local report
tests cover display record boundaries, connector device mask, SMC
header extents and cold-start behavior. Stock, Pro and Hybrid await the
comparative qualification process. No winner has been selected.
[Display route report](../firmware/analysis/phase4/display-routes.json) · [SMC notes](SMC_DPM.md)
