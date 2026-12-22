# MI25 H3 experiment

Standalone files for a prepared workstation. The installer does not provision this stack. The paths, PCI addresses, fan input, Python 3.12 and ROCm runtime layout are machine specific. Verify them before use. The ordinary start-mi25 launcher has no watchdog.

ComfyUI 1d52500c4fc7e10521c0dca67363dacf8f90a913, comfy-kitchen 0.2.44 and gfx900 PyTorch 2.12 ROCm 10.1. Copy this directory over the checkout. From its root, copy the installed comfy_kitchen directory from .venv/lib/python3.12/site-packages into episode-tools/vega and run:

    patch -d episode-tools/vega -p1 <vega.patch

This isolated fallback works around HIPBLAS_STATUS_INVALID_VALUE in INT8 matmul. Check model license eligibility before download. Use the five verified files in h3-files.json. Supply your own input/reference.png. The public example uses a replacement prompt. The optional shots.py utility needs the upstream MiniMax H3 T2V workflow saved as user/default/workflows/MiniMax-H3-T2V.json.

The short test requires Brown 110 W and Green 200 W, automatic clocks and active Wathai cooling. Close other inference jobs. From ComfyUI run:

    bash episode-tools/launch200 --fp32-text-enc --reserve-vram 5
    journalctl --user -fu h3-preview

Once ready on 8190, run python3 episode-tools/short.py in another terminal from the same directory. After saving, stop with systemctl --user stop h3-preview and restore prior caps in Astra. The test used a 29 GiB memory budget and 1 GiB swap allowance.

The 224×128, 22-frame, eight-step trial completed in 34m25s with audio and visual artifacts. Green peaked at 228 W and 64°C. A separate 448×256 124-frame trial at factory power stopped at 262 W. Long renders remain unverified.
