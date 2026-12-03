# Ubuntu 24.04 compute compatibility

| Component | Phase 3 evidence | Remaining gate |
| --- | --- | --- |
| AMDGPU and KFD | Host enumerates Raven Ridge `1002:15dd`. `rocminfo` exits 1 because the current user cannot open `/dev/kfd` read-write. | Stock MI25 initialization and KFD access under the target user. |
| LLVM AMDGPU, HIP and HSA | `BUILD_PASS`, `ARCHITECTURE_VERIFIED`, `STARTUP_PASS` for the isolated Noble candidate. Clang 17.0.6 linked a native gfx900 HSA ELF and embedded it in the HIP executable. The host-side HIP version API returned `50731921`. | BDF-bound kernel launch and comparison of 1,048,576 FP32 additions. |
| rocBLAS and Tensile | Ubuntu rocBLAS `5.5.1+dfsg-5` supplies two gfx900 ELF code objects and answers the version API with `2.47.0.`. The staged HIP program links a FP32 SGEMM correctness check. | Actual SGEMM dispatch, full matrix comparison and FP16 testing. |
| hipBLAS | Noble package `5.5.1-4` linked into an isolated probe. The host loaded hipBLAS and returned `HIPBLAS_STATUS_SUCCESS`. | MI25 FP32 SGEMM and FP16 execution. |
| PyTorch and TheRock | AMD nightly `2.12.0+rocm10.1.0a20260823` imported on the development host. Five eager CPU checks passed. A native gfx900 ELF header was verified in each of the Torch, BLAS, FFT, RNG, and RCCL kernel packs. | Native GPU dispatch, MIOpen operation coverage, multi-GPU RCCL, Triton and `torch.compile`. |
| RADV and Vulkan | The Phase 2 CPU Vulkan fixture returned 64 correct FP32 values. Phase 3 built the Vulkan PCI BDF discovery helper against the pinned llama.cpp backend. | Target RADV enumerates the requested BDF and the actual GPU produces matching outputs. |
| llama.cpp | The pinned Vulkan build starts. A fresh model download, checked GGUF quantization and two CPU completions per F32, F16, Q4_0, Q5_0 and Q8_0 all passed the eight-token reference. | Vulkan GPU offload and separate latency, throughput and model-splitting measurements. |
| Transformers, Ollama, ComfyUI, Wan, HunyuanVideo, LTX-Video | `NOT_RUN`. [Pinned media source review](../video-generation/candidates.json). | Framework correctness, fixed small workloads and memory measurements. |

AMD identifies ROCm 4.5 as the last officially supported ROCm release for MI25. TheRock lists gfx900 as build-passing at the pinned revision. Its sanity and release columns are unmarked. [AMD ROCm 4.5 release notes](https://github.com/ROCm/ROCm/blob/rocm-4.5.2/README.md#amd-instinct-mi25-end-of-life) · [TheRock GPU status](https://github.com/ROCm/TheRock/blob/40538993b5132b6a9bf6c395ceba6472fec475e5/SUPPORTED_GPUS.md)

## Reproduce the isolated HIP candidate

On Ubuntu 24.04 amd64, run with a normal user and a healthy Ubuntu APT index. The lab uses the host linker, basic C/C++ development headers, system libraries, Python 3.11+, `dpkg-deb`, `timeout` and APT's download mode. Allow approximately 4 GiB per HIP+BLAS work directory and archive cache combined. Use one or both commands with different fresh paths.

```sh
python3 -m rocm.lab stage /tmp/vega-hip-a --with-blas --cache /tmp/vega-deb-cache
python3 -m rocm.lab stage /tmp/vega-hip-b --with-blas --cache /tmp/vega-deb-cache --offline
python3 -m rocm.lab stage /tmp/vega-hip-c --with-hipblas --cache /tmp/vega-deb-cache
```

Package files are pinned by name, version, byte count and SHA-256. Store the archive cache if pinned Ubuntu versions become unavailable. Staging extracts archives and compiles only in its work directory. Host apt databases, drivers and firmware remain outside the staged toolchain. `report.json` carries status and artifact hashes. `build.log`, `startup.log` and `rocminfo.log` retain the underlying output. The lab builds the small HIP program, upstream `rocminfo` from its pinned single-file source and the version probe. Ubuntu supplies the packaged compiler and GPU libraries. The phase build initially lacked `clang-offload-bundler`. The final lock includes `clang-tools-17`, and a fresh offline extraction and build passed. [Pinned package lock](../rocm/noble-hip-lock.json) · [Build and startup evidence](../benchmarks/phase3/noble-hip-startup.json)

On the target with `/dev/kfd` access and the cooling and stock-baseline prerequisites, run the BDF-bound HIP smoke. Replace BDF and HIP index with observed values.

```sh
python3 -m rocm.lab validate-device /tmp/vega-hip-a --hip-index 0 --pci 0000:03:00.0
```

`NUMERICAL_PASS` covers this executable, GPU identity, vector addition and optional FP32 SGEMM only. The smoke rejects a different BDF or non-native gfx900 architecture. Its result does not grant firmware or runtime tuning admission. Remove isolated build products with `python3 -m rocm.lab clean /tmp/vega-hip-a --confirm-delete`. Logs and cached archive files remain available for analysis.

The hipBLAS profile also stages rocSOLVER and libfmt. Allow about 6 GiB
for its build and archive cache. The probe calls both rocBLAS and hipBLAS
SGEMM on the target and compares 6,144 results per call to scalar FP32
arithmetic. The successful compile and startup report covers the linked
probe and packaged libraries. [hipBLAS evidence](../benchmarks/phase3/noble-hipblas-startup.json) · [Ubuntu package source](https://packages.ubuntu.com/source/noble/hipblas)

## Stage and check the native gfx900 PyTorch candidate

This experimental configuration uses a separate AMD nightly ROCm SDK
set. The base Ubuntu HIP staging above uses a different runtime. The
lock pins archive URLs, sizes and SHA-256. On Ubuntu 24.04 amd64 with
CPython 3.12, pip, and libzstd, allow at least 8 GiB free if wheel cache and
installation share a filesystem. The archive inventory verifies a
linked AMDGPU HSA ELF header from the first compressed frame of each
listed pack.

```sh
python3 -m rocm.torch_lab fetch /path/to/torch-cache
python3 -m rocm.torch_lab inventory /path/to/torch-cache
python3 -m rocm.torch_lab stage /path/to/torch-cache /path/to/new-torch-work
python3 -m rocm.torch_lab verify /path/to/new-torch-work
```

The isolated install passed an import and eager CPU tests for FP32
matrix multiplication, causal attention and causal 3D convolution.
The attention and convolution paths cover FP32 and FP16 input/output
with FP32 accumulation. The dependency check reports missing Triton.
The isolated eager configuration leaves Triton, NumPy interchange and
compiled graphs pending. AMD supplied the wheels, and this session
validated package content and startup. [Pinned wheel lock](../rocm/therock-torch-eager-lock.json) · [Measured verification](../benchmarks/phase3/therock-torch-eager.json) · [AMD nightly gfx900 device-wheel index](https://nightly.repo.amd.com/rocm/whl-next/amd-torch-device-gfx900/)

After Stock cooling and baseline checks, run the same numerical checks
on the recorded MI25 BDF and HIP index.

```sh
python3 -m rocm.torch_lab verify /path/to/new-torch-work --hip-index 0 --pci 0000:03:00.0
```

Device admission requires `/dev/kfd` access, PCI device `1002:6860`,
PyTorch architecture `gfx900` and the same BDF from the isolated HIP
runtime. A CPU pass or sampled kernel header establishes no physical
GPU result.

## Reproduce the llama.cpp CPU and Vulkan checks

```sh
inference/stage-vulkan-noble.sh /tmp/vega-llama
python3 -m inference.llama_lab /tmp/vega-gguf --bin /tmp/vega-llama/llama-vulkan/build/bin
python3 -m inference.llama_lab /tmp/vega-gguf --bin /tmp/vega-llama/llama-vulkan/build/bin --offline
```

The lab checks the model file hash, generates or checks four pinned GGUF variants, binds the supervised server to loopback with an ephemeral API key and compares two greedy completions per format to saved reference IDs. The original 1.2 MB GGUF comes from the exact Hugging Face revision in the model lock. No model files are tracked here. The clean download and inference ran on the CPU. [Model and quantization lock](../inference/model-lock.json) · [CPU reference](../benchmarks/phase3/llama-cpu-reference.json)

Append `--gpu-pci 0000:03:00.0` to the offline command for the Vulkan check once the MI25 is available. Discovery queries the same ggml Vulkan backend as `llama-server` for its PCI identifier. The check requires a unique match and an actual GPU-layer offload log entry. GPU results still require physical validation.

## Media workload preparation

The pinned media matrix records which upstream pathways depend on CUDA, BF16 or FP8-specific operators and candidate alternatives. Start with the non-FP8 LTX-Video 2B distilled path after a native PyTorch baseline. Compare math attention and 3D VAE operations with bounded CPU references before downloading a large production checkpoint. Preserve dtype and numerical tolerance in the test record. A successful FP32 fallback leaves the cost and memory trade-offs unresolved. [Media candidates](../video-generation/candidates.json)

The independent NumPy fixture checks 5,088 values against scalar FP64
references. It covers full and causal attention, causal Conv3d with
replicated temporal padding, multiple chunk lengths, and prefix
invariance under later frame changes. Run the pinned CPU fixture from
the repository root in a disposable Python 3.12 environment.

```sh
python3 -m venv --without-pip /path/to/video-check
python3 -m pip --python /path/to/video-check/bin/python install --require-hashes --no-deps \
  -r video-generation/requirements-operators-cpu.txt
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 /path/to/video-check/bin/python -m video-generation.operators
```

Full-model execution remains pending. [NumPy CPU evidence](../benchmarks/phase3/video-operators-cpu.json)

`python3 video-generation/budget.py layout.json` checks individual card and host RAM budgets. The JSON accepts a `cards` object with one to four named allocations and a `host` allocation. Each entry contains `capacity_mib`, `weights_mib`, `activation_peak_mib`, `workspace_mib` and `reserve_mib`. Capture device-free VRAM and host-available RAM under the same concurrent load. Assign each unsharded tensor to the single card that holds it, include pinned host buffers and resident weights in host allocations, and include duplicated weights wherever the framework replicates them. Four 16 GiB cards offer up to 64 GiB aggregate before reservations and fragmentation. `BUDGET_FITS` checks supplied arithmetic and leaves execution as `NOT_RUN`.
