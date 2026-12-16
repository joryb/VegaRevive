# Memory and model selection

[Qwen4 upstream figures](https://huggingface.co/litert-community/Qwen4-35B-A3B)
are estimates for other hardware. No Qwen4 files were downloaded.

| --model | Disk GiB | GPU GiB | Single MI25 |
|---|---:|---:|---|
| q2 | 20.5 | 10.0 | first candidate |
| q3 | 24.9 | 14.1 | little space for KV and workspace |
| q4 | 27.4 | 16.9 | exceeds nominal capacity |

The export demand-pages its per-layer n-gram embedding table. This depends on
the model layout. It cannot be inferred for generic GGUF weights. Sparse
expert routing saves active compute but does not eliminate expert storage.
Disk page faults and GTT staging can inflate latency or RAM usage. See
[upstream issue 2480](https://github.com/google-ai-edge/LiteRT-LM/issues/2480).

The default disables compiled-artifact caching and reuses an engine across
requests. Each request starts a separate conversation. The default 4 GiB
supervised RSS budget targets smoke tests. Review available RAM and select
--ram explicitly before larger workloads. The disk reserve check covers
acquisition only. No new KV quantization, expert caching or llama.cpp
changes were justified by the short tests.
