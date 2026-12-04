# Video generation readiness

The first target remains non-FP8 LTX-Video 2B distilled. Publisher metadata
at the recorded revision contains `ltxv-2b-0.9.6-distilled-04-25.safetensors`
and a separate 2B 0.9.8 distilled checkpoint. The similarly named
`Lightricks/LTX-Video-2B-0.9.6-Distilled-04-25` repository contains license
and documentation files only. Its name must not be mistaken for a complete
Diffusers snapshot. See `benchmarks/phase6/model-provenance.json` for exact
revisions and the observed file inventory.

The prepared collector requires a hash-bound Diffusers-format snapshot.
Dropping a monolithic distilled file beside another model's configured
weights does not select that checkpoint. Conversion and source-to-snapshot
verification remain required. LTX license terms are checkpoint-specific;
source tooling does not grant weight redistribution permission.

Prepared execution records resolution, frame count, steps, seed, precision,
per-step latency, generation time, peak allocated VRAM, host high-water RSS
and output checksums. It enables supported VAE tiling and attention slicing
on that pipeline instance and selects math SDPA within a local context.
Actual pipeline/operator compatibility is untested. The new chunked
operators are modular APIs; they are not silently installed as model-wide
patches.

The LTX entry uses bounded 8n+1-frame geometry and rejects unsupported
precision and large decoded outputs before model loading. Wan and Hunyuan
entries require their own validated precision and checkpoints. No BF16 or
FP8 hardware claim is made. Existing per-card memory estimates and resumable
FFmpeg clip assembly remain available. AI generation, frame interpolation,
upscaling and multi-GPU model sharding remain unqualified.
