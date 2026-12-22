# Isolated environment manager

For the separate experimental X99-A installer, see [MI25 workstation restoration](MI25_WORKSTATION.md). The host isolation guarantees below apply only to the environment manager.

The new commands manage user-owned directories and never replace host drivers,
change boot parameters, install kernel modules or modify global packages.
The production manifest is blocked. Existing --stage-hip/--stage-vulkan commands
remain available. `--plan` now plans managed environments; the previous host
report remains available through `./diagnose.sh --output report.json`.

```sh
./install.sh --plan
./install.sh --check
./install.sh --dry-run
./install.sh --runtime vulkan --bundle SDK_ARCHIVE --root NEW_ROOT --experimental --yes
./install.sh --verify --runtime vulkan --root NEW_ROOT --yes
./install.sh --rollback --runtime vulkan --root NEW_ROOT --yes
./install.sh --recover --root NEW_ROOT --yes
./install.sh --uninstall --runtime vulkan --root NEW_ROOT --yes
./install.sh --runtime hip --cache PINNED_CACHE --root NEW_ROOT --experimental --offline --yes
```

Without --yes an actual terminal prompts before changes. Unattended changes
require --yes. Plan/check/dry-run do not create the installation root. Optional
--output writes a new report only when requested. Runtime staging requires the
supported Ubuntu24.04 x86_64 host, disk reserve and explicit experimental mode.
Vulkan uses a hash-verified SDK containing compiled llama/device-discovery tools.
HIP delegates to the existing pinned Noble HIP/hipBLAS laboratory. A cached
archive is verified again during staging. No model weights are acquired.

Generations are journaled before work and activated only after payload inventory
is complete. Runtime activation here means selecting a workspace generation;
it is not hardware qualification or production activation. Rollback verifies
previous bytes and switches only managed state. Failed/interrupted payloads and
logs are retained; recovery refuses a still-present worker PID. The installer
does not kill unknown processes or delete unrelated directories. Uninstall
removes unchanged recorded files, preserves modified/unmanaged files and never
follows external symlinks. Safe internal library/documentation links are retained.

Full ComfyUI dependency installation remains BLOCKED pending a coherent pinned
framework lock; source staging and compatibility planning are separate commands.

Verification covers the originally recorded managed files. New runtime-generated
files, including Python bytecode caches, are reported as untracked; they are not
an execution-integrity certification. Modified or missing managed files fail
verification. Uninstall preserves and reports untracked files as well as changed
managed files. Production activation remains blocked in every case.
