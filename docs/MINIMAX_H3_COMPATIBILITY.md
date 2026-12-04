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
