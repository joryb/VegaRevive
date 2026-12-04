# Optional ComfyUI integration

The integration is a separate diagnostics/planning package. It does not patch
ComfyUI core or globally monkey-patch PyTorch. Native H3 GPU inference is BLOCKED.
ComfyUI's GPL source, workflow licenses and model license are separate obligations.
The full application dependency environment is not yet a qualified install profile.
Never run floating `pip install -r requirements.txt` against a working ROCm
candidate: the pinned source requirements include unconstrained torch/torchvision
and other components that can resolve to an incompatible GPU stack.

```sh
python3 -m inference.comfy audit
python3 -m inference.comfy plan /path/to/configuration.json
python3 -m inference.comfy workflow /path/to/configuration.json
python3 -m inference.comfy stage-source /path/to/pinned-ComfyUI.tar.gz /new/source/directory
python3 -m inference.comfy install-node /new/source/directory
```

The archive URL, exact size and SHA-256 are in upstream-lock.json. Source staging
checks every archive path/type/bound and never executes an install script.
The diagnostics node needs VegaRevive on PYTHONPATH and returns read-only runtime
JSON. No power, firmware, shell or download controls are added to ComfyUI.

Configurations and prepared API workflows are in inference/comfy/profiles/ and
workflows/. The unchanged upstream UI template remains available with MIT notices.
The native API graph is retained with Apache notices; generated workflow changes
are returned explicitly. Plans require actual per-device free memory and host
budgets; supplied synthetic identities remain synthetic planning data.

Model acquisition is opt-in, bounded and hash-verified:

```sh
python3 -m inference.comfy models /private/model/cache PINNED_MODEL_PATH   --download-models --license-reviewed --budget-bytes EXPLICIT_TOTAL_BYTES
```

Review license eligibility independently. This command never checks legal rights
or establishes kernel compatibility. Large files are not included in Git/SDK.
Interrupted files are retained for exact HTTPS byte-range resume and final hash
validation. Cache paths reject symlink traversal and output replacement.

Read-only benchmark observations and media checks:

```sh
python3 -m inference.comfy observe --endpoint http://127.0.0.1:8188 --prompt-id EXISTING_ID
python3 -m inference.comfy validate-media CLIP.mp4 --width 608 --height 352 --frames 39
```

Observing external jobs never submits or interrupts them. Completion alone does
not prove GPU execution. The media validator checks stereo audio, exact video
geometry/frame count/rate/duration and a full error-failing decode. It cannot
prove semantic quality, temporal model correctness or absence of CPU fallback.
Physical H3 benchmark launch/per-component instrumentation remain unfinished;
use the attended Stock collector workflow for foundational GPU commissioning.
