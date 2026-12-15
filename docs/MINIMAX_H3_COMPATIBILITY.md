# MiniMax H3 compatibility with gfx900

Status: BLOCKED for physical MI25 inference. No weights or generated H3 media
were downloaded. No current evidence establishes a complete gfx900 pathway.
The pinned dependency/source manifest is inference/comfy/upstream-lock.json;
compatibility-matrix.json separates static, CPU and device evidence.

ComfyUI46cae1dcdc9aa948ab48af9a894005fb48956f70 contains native joint video/audio
nodes. Its AV grid is17k+5 frames at24fps; the video latent uses24 channels,
spatial downsampling16, and5 latent steps per17-frame block after the first
5 frames. The audio latent uses32 channels,2 dimensions and40 steps/second.
These are source-level layouts, not MI25 measurements.

The pinned Comfy-Org asset revision is4b53a35191437de05370da548e59aeabe2a5a09a.
Pruned INT8 ConvRot diffusion weights are20,970,379,616 bytes; the INT8 text
encoder is27,141,342,152 bytes; the FP16 video VAE is5,207,808,496 bytes and
FP32 audio VAE605,254,808 bytes. File sizes are checkpoint sizes, not required
VRAM. The pruned W6A8 file is15,983,746,636 bytes and still needs working memory,
other components and an architecture-compatible implementation.

The official template includes NVFP4 text weights and mixed-precision paths.
This is not evidence of native NVFP4/BF16/FP8 on Vega. The generated research
API configuration chooses INT8 text weights, preserves native audio links and
adds no acceleration/cache plugin. INT8 ConvRot remains unqualified on gfx900.
FP32 dequantization is a possible primitive fallback with additional bandwidth,
workspace and numerical costs; it is not an integrated H3 loader.

The AMD INT8 plugin explicitly reports validation on RX7900XTX/gfx1100. It
imports Triton paths and preserves precision-sensitive BF16/FP16/FP32 model
layers. The two-T4 project uses CUDA, NCCL and SM75/TileLang kernels; its measured
results do not transfer to MI25. JH427's optional lanes include approximate
caching and Turbo/Spectrum integrations and have mixed licenses. None is enabled
by default. Repositories without a clear source license are not copied as code.

The upstream model license is a restrictive community agreement, not an OSI
license. Its territory clause excludes the US, EU, UK and South Korea and
provides a separate-licensing route. No legal eligibility is inferred from
an opt-in checkbox. Review the pinned publisher license before acquisition:
https://huggingface.co/MiniMaxAI/MiniMax-H3/blob/12253298adb81e36757eabebb81d2ba1c0cc70cc/LICENSE

Sources:
https://github.com/Comfy-Org/ComfyUI/tree/46cae1dcdc9aa948ab48af9a894005fb48956f70/comfy/ldm/minimax
https://huggingface.co/Comfy-Org/MiniMax-H3/tree/4b53a35191437de05370da548e59aeabe2a5a09a
https://github.com/DrBearJew/ComfyUI-INT8-Fast-ROCM-ConvRot/tree/7e28a7e373f1ae3ff2101826ea57225c216ea98c
https://github.com/chinokikiss/minimax-h3-2xt4/tree/35b830b3c68aa5da0428daf5b9e7811b41664023

## Phase 13 H3 findings, 2026-12-15

Implementation [4b2142b](https://github.com/joryb/VegaRevive/commit/4b2142b2d85b0c19a52ca71414ca722d8911a4be) on `phase-13-h3`, based on Phase 12 commit `1be2906`.

**The Vulkan engine executed numerical operations on a physical gfx902 GPU.
H3 generation on MI25 remains blocked.** No weights were downloaded, no H3
clip was generated and there are no inference speed, synchronization quality
or multi-GPU scaling results. No failing H3 operation on gfx900 has been isolated.

### Development machine

| Observation | Value at test time |
|---|---|
| Host | Ubuntu 24.04, kernel 7.0.0-44-generic, Ryzen 5 PRO 2400GE |
| Adapter | Raven Ridge Radeon Vega 11, gfx902, 1002:15dd rev d6, 0000:09:00.0 |
| Firmware and driver | SWBRT34978.001, amdgpu, Mesa RADV, renderD128 accessible |
| Link as reported by sysfs | 8.0 GT/s ×16 on the APU host. X99 topology remains unknown |
| Memory | 1 GiB dedicated VRAM plus shared memory, 6.7 GiB system RAM, 4 GiB swap |
| Storage | About 862 MiB free on the project volume and 1.8 GiB on root after build cleanup |
| Sensor snapshots | 62–68 °C, active core 400 MHz and memory 1333 MHz at sampling. No power1_cap reading |
| Vulkan capabilities reported by GGML | Wave64, FP16, 64 KiB shared memory. No BF16, FP4, integer dot or matrix cores reported |
| HIP | Current user lacks KFD access. No physical HIP test this session |

The workstation with two MI25s was unavailable. No firmware, drivers or
thermal settings changed. No architecture override was used.

### Engine and numerical checks

The [pinned upstream release](https://github.com/leejet/stable-diffusion.cpp/releases/tag/master-1248-c48ce01)
uses sd.cpp `c48ce0100162b7ee95638844b5d21602b5f7f4fc` and GGML
`5db9ef67837ac4595b7d1470ef8070bf6c69b0f3`. CPU and Vulkan Ubuntu
binaries passed SHA-256 verification and enumerated devices. The Vulkan ZIP
digest is `1941732181fdeef66f864571ccbb2959dccc5eb9099307fba202a01e906bc79f`.
The temporary installation was under `/tmp/vr-h3-vk-1000/verified`.
Use the installer below to reproduce it.

| Check | Evidence |
|---|---|
| PCI-bound Vulkan arithmetic | PASS, 64 elements on gfx902 using the dedicated APU smoke build |
| GGML FP16 weights × FP32 inputs | PASS, 32 × 64 by 64 × 8, 256 outputs, maximum absolute error 0, tolerance 0.001 |
| GGML softmax | PASS, 256 outputs, maximum absolute error 4.7666486e-09, tolerance 0.0001 |
| HIP softmax | Compiled softmax.cu.o with the isolated TheRock SDK. LLVM identified amdgcn-amd-amdhsa--gfx900. No execution |
| Targeted tests | 7 ComfyUI tests and 2 local queue/media tests passed. Full regression suite was not rerun for this branch |
| HTTP smoke | Unauthenticated list returned 403, authenticated enqueue 202 and list 200. The job failed admission on the development host |
| Media integrity | FFmpeg test pattern with tone passed, black clip rejected. No generated dialogue tested |

The [GGML probe](../inference/h3_probe.cpp) uses the engine's backend directly,
compares against a CPU reference and rejects nonfinite values. It cannot
establish correctness of the diffusion model. The [Vulkan installer](../inference/install-h3-vulkan.sh)
uses a matching PCI enumeration helper. The probe was compiled and run
separately before its compilation step was added to the installer.

The Vulkan source build needed SPIR-V headers in the compiler include path.
After fixing that, I stopped the single-worker build when compiler memory
exceeded 3 GiB and available RAM fell below 700 MiB. The isolated HIP SDK
resolved the initial missing ROCm root error. Full HIP linking and a matched
HIP versus Vulkan generation benchmark remain open. Local logs were saved
outside Git in `../vr-h3-build/{vk,hip,hip2,kernel}.log`.

### Selected sd.cpp model set

The [model lock](../inference/h3-lock.json) records byte counts, immutable
revisions and expected SHA-256 values from repository metadata. File contents
have yet to be downloaded and verified. The first four files form one job.

| Component | File | Bytes |
|---|---|---:|
| Diffusion | minimax_h3_fl2va_pruned-Q4_K_M.gguf | 11,420,663,904 |
| Text encoder | qwen3vl_32b_minimax_h3-Q4_K_M.gguf | 18,218,065,024 |
| Video VAE | minimax_h3_video_vae_fp16.safetensors | 5,207,808,496 |
| Audio VAE | minimax_h3_audio_vae_fp32.safetensors | 605,254,808 |
| Alternative diffusion | minimax_h3_ref2va_pruned-Q4_K_M.gguf | 11,420,663,904 |

FL2VA totals 35,451,792,232 bytes. Keeping both diffusion variants totals
46,872,456,136 bytes. The encoder alone exceeds one 16 GiB allocation.
The [upstream H3 guide](https://github.com/leejet/stable-diffusion.cpp/blob/c48ce0100162b7ee95638844b5d21602b5f7f4fc/docs/models/minimax_h3.md)
informed this selection. Neither alternative ComfyUI GGUF conversions nor
distilled LoRAs were validated. [ComfyUI issue 16160](https://github.com/Comfy-Org/ComfyUI/issues/16160)
was open at review. The fallback attention path remains unverified.

### What to measure next

Start with a single qualified card, 864 × 480, 107 frames at 24 fps
(4.46 seconds), 20 steps and seed 42. Inspect raw logs, memory pressure,
thermals, video continuity and sound alignment before expanding the workload.
Repeat with identical inputs on two qualified cards. The first is assigned
diffusion and the second text encoding and VAE. The actual audio VAE placement
needs confirmation. No tensor split, pooled VRAM or speedup is established.
For a larger workstation, 64 GiB host RAM and 80 GB free SSD space are
planning estimates. Three-card placement is outside the current runner.

The [runner](../inference/h3.py) and [queue](../inference/h3_api.py) record
elapsed time, sampled device peaks, a compressed thermal trace, engine logs,
JSON and Markdown results. Per-stage latency, process-specific GPU attribution,
peak host RSS reporting and model-level NaN detection remain incomplete.
Successful media checks require decoded audio and video, expected frame count
and size, timing within tolerance, audible signal and no sustained near-black
output. Human review is still needed for dialogue and semantic synchronization.
No stock qualification or license gate should be bypassed.

Reproduce the targeted tests from the checkout with FFmpeg installed.

```bash
python3 -m unittest discover -s tests -p test_phase7_comfy.py
python3 -m unittest discover -s tests -p test_h3_local.py
```

## Local sd.cpp preview

From the phase-13-h3 checkout on Ubuntu 24.04 x86-64 use Python 3.12,
FFmpeg with libx264 and AAC, curl, git, unzip, g++, Mesa RADV and Vulkan.
Use the same private state directory as the LLM service for GPU reservations.
Replace the board directory with the completed stock qualification directory.

```bash
bash inference/install-h3-vulkan.sh "$HOME/h3-vulkan"
opts=(--engine "$HOME/h3-vulkan/sd-cli" --backend vulkan --devices 0 --board-state "$HOME/stock-A" --models "$HOME/models/h3")
python3 -m inference.h3 check "${opts[@]}"
```

Only continue if independently eligible under https://huggingface.co/MiniMaxAI/MiniMax-H3/blob/main/LICENSE
and after confirming storage for 35,451,792,232 bytes plus output and reserves.

```bash
python3 -m inference.h3 fetch "${opts[@]}" --license-reviewed
echo '{"prompt":"A red canoe crosses a lake. Gentle splashing sounds in rhythm with each stroke.","frames":107,"width":864,"height":480,"steps":20,"seed":42}' > lake.json
python3 -m inference.h3 generate "${opts[@]}" --license-reviewed --job lake.json
export VEGA_H3_TOKEN=$(openssl rand -hex 32)
python3 -m inference.h3 serve "${opts[@]}" --license-reviewed
```

Use Bearer authentication on 127.0.0.1:8793. POST JSON to /jobs, GET /jobs
or /jobs/ID, DELETE /jobs/ID to cancel and GET /jobs/ID/video for MP4.
Optional first and last images use local paths in CLI jobs or base64 PNG
in API jobs. For reference conditioning fetch with --model ref2va and
specify model ref2va and reference in the job. Use the same hardware
configuration when resuming a queue. Review stderr.log and telemetry in
the private h3 job directory before retrying errors. Avoid concurrent
worker launches with different state directories.

One card uses disk residency by default. For two independently qualified
cards use --devices 0,1 with two --board-state arguments. The second
handles te and vae. VRAM budgets are per device. Larger cards can try
higher vram up to 15 GiB. Increase --ram only with adequate host RAM.
Timing and audio-level checks cannot prove dialogue synchronization.
GPU busy samples alone do not identify the submitting process.

For source builds use bash inference/build-h3.sh vulkan /path/to/work
with CMake, Ninja, Vulkan headers, spirv-headers and glslc, or hip with
ROCM_PATH pointing to a complete gfx900 HIP SDK. CPU is diagnostic only.
Full source builds, MI25 generation and dual GPU placement remain unverified.
