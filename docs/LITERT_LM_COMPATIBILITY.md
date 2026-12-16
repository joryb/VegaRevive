# LiteRT-LM experimental backend

The optional Linux text backend is separate from llama.cpp, ROCm and H3.
Run from this checkout on Ubuntu 24.04 x86-64 with Python 3.12 and venv.
Choose a new environment. Keep any working environment until the new one passes.

```bash
bash inference/install-litert.sh "$HOME/vr-lite"
py="$HOME/vr-lite/bin/python"
"$py" -m inference.litert devices
# Only after reviewing the selected checkpoint license
"$py" -m inference.litert fetch --model smoke --license-reviewed
"$py" -m inference.litert run --backend cpu --model smoke
```

For an attended stock-qualified workstation set BDF and BOARD to the selected
PCI address and its existing stock state directory. Use the same state root
as other VegaRevive jobs. Observe the printed attempt directory for logs.

```bash
"$py" -m inference.litert run --device "$BDF" --board-state "$BOARD" --model smoke --repeat 2
```

Check stderr.log for Selected adapter, RADV and backend=Vulkan. Inspect
run-*.json and telemetry.jsonl.gz. Missing KFD/render access, stock evidence,
required sensors or watchdog heartbeat blocks the supervised path. No driver
or firmware changes are required by this installer. Roll back by switching
interpreters. Uninstall by removing only the dedicated virtual environment
after stopping its processes. Models in ~/models/litert are independent.

| Path | Status | Scope |
|---|---|---|
| CPU Qwen3 | PARTIALLY VERIFIED | Runs, arithmetic failed |
| WebGPU RADV gfx902 | VERIFIED | Two short text requests on the development APU via direct Python generation |
| Stock MI25 or native WX9100 | NOT TESTED | Requires board validation |
| Cross-flashed MI25 | BLOCKED | Separate board and firmware admission |
| Qwen4 Q2/Q3/Q4 | BLOCKED | Available storage and GPU capacity |
| Desktop GPU sharding | UNSUPPORTED | No split path in this integration |
| Multimodal and agent tools | NOT TESTED | Text endpoint only |

The development APU used a separate bounded smoke harness, 35 s timeout,
temperature and available-memory stop checks. The operator CLI rejects this
APU for stock Vega 10 qualification. No custom shaders or subgroup changes
were needed to obtain these responses. The runtime does not expose sufficient
evidence here to claim exact wave size, operator precision, alignment limits
or complete GPU delegation. No architecture spoofing or shader patch was used.

## Source and license trail

Upstream snapshots inspected or recorded for comparison, independent of the
installed wheels. These are not claims about the wheels' internal source hashes.

- LiteRT-LM e03e442471f13e8f2ccedd0e170bc7eb92ac5576 and LiteRT 149fe8a68755f4250176fb4074b3f0b73faa2d7b (Google, Apache 2.0)
- Dawn dfffee1febc49d7c1e470c3f42859f47d5507659 (BSD-style), llama.cpp db1abdd89d154a3cdd3261c233529c86267b123e (MIT)
- [Qwen3](https://huggingface.co/litert-community/Qwen3-0.6B) and [Qwen4](https://huggingface.co/litert-community/Qwen4-35B-A3B) cards declare Apache 2.0. See inference/litert-models.json for pins.
- No weights or upstream binaries committed. Retain upstream notices and review transitive licenses before redistribution.

Useful upstream contributions would expose PCI adapter selection in Python,
per-op delegation and subgroup diagnostics, and a reproducible CPU/GPU token
divergence case with matched logits and sampling. The observed output difference
alone does not establish a compiler defect.
