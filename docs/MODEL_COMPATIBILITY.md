# Model qualification

Every model currently remains NOT_RUN on an MI25. Publisher availability,
a fitting memory estimate and framework startup are insufficient to mark
a model supported. The model metadata report pins publisher revisions
without acquiring weights.

| Candidate | Prepared pathway | Remaining requirement |
| --- | --- | --- |
| Small locked GGUF | CPU reference and explicit Vulkan collector | Native HIP build and physical rates |
| Llama/Qwen/Mistral/DeepSeek | Explicit layer/KV/workspace estimator | Actual architecture and quantization qualification |
| Stable Diffusion 1.5 / SDXL | Local Diffusers image collector | Pinned framework environment and GPU output |
| FLUX schnell | FP16/FP32 local collector entry | Gated acquisition, memory and operator qualification |
| LTX-Video | Local LTXPipeline entry and chunked operator tests | Selected distilled checkpoint conversion, framework and GPU qualification |
| Wan / Hunyuan | Named local pipeline entry | Precision, memory, checkpoint and device correctness |

```sh
python3 -m compute.model_qualification LOCAL_SNAPSHOT manifest.json
python3 -m compute.model_qualification LOCAL_SNAPSHOT manifest.json --execute --attended --stock-state PRIVATE_BOARD_STATE --hip-index HIP_INDEX --output NEW_OUTPUT
```

The manifest requires `pipeline`, `precision`, `width`, `height`, `frames`,
`steps`, `seed`, `prompt`, `memory_budget_bytes`, `host_budget_bytes`, exact
`expected_versions` for Torch and Diffusers, and a complete `files` map
from relative filenames to SHA-256. `model_index.json` must be included.
Only safetensors weight loading is enabled. Symlinks, executable Python,
unbound members, pickle files and BF16/FP8 checkpoint encodings are
rejected. The snapshot is verified before and after execution.

The worker records finite output geometry, checksums, step timings, memory
peaks and versions. This is execution evidence. Semantic quality and
numerical-reference qualification remain NOT_RUN. CPU reference execution
requires explicit `--cpu-reference` and FP32, and never becomes GPU evidence.
No model or dependency is downloaded by this collector. Multi-GPU component
placement and automatic CPU offload are not implemented in this pathway.
