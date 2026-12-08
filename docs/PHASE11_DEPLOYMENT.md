# Ubuntu community runtime candidates

SDK0.11 keeps VegaRevive's existing native HIP and Vulkan paths alongside two
separately pinned community candidates. Neither is a production default.
`rocm/community-images.json` pins seven image manifests/configurations and their
ordered layer digests. This does not establish image-to-source correspondence,
complete licensing clearance or physical correctness.

## Commands and isolation

```sh
python3 -m rocm.community list
python3 -m rocm.community plan llama-6.4.4 --storage /external/new-private-store
python3 -m rocm.community plan llama-7.2.1 --storage /external/new-private-store
python3 -m inference.hip_deployment --help
python3 -m inference.llama_lab --help
```

The optional `rocm.community acquire` command uses rootless Podman, a private
store/config/auth, real HOME preserved, no remote connection and no image
entrypoint. It monitors reserve, time and log bounds and journals failures.
The current development host lacks Podman and denies unshare/bwrap user mapping.
Full container execution remains BLOCKED independently of storage. No Docker
daemon fallback, host security change or global installation was performed.
Upstream Toolbox/Distrobox home and host-network integration is not adopted.
The fixed `version-plan` has no GPU, home or credential mount and no network;
it is a preview, not an executed/qualified command.

The image userland is Ubuntu24.04; the reference author's Fedora43 host supplies
its own kernel/AMDGPU/KFD. A container does not replace the host driver. On the
target Ubuntu host, discover each BDF's actual render node and KFD permissions;
do not change SELinux/AppArmor/sysctls or assume one card's access applies to all.

## Reproduce the inspected partial library environments

Use an external private cache on a filesystem with sufficient observed space.
The two large base layers are7,367,046,597 and5,472,758,936 compressed bytes.
All layers used here were acquired and their SHA-256 verified. Example acquisition
of all locked ROCm layers (not execution of any downloaded script):

```sh
python3 - <<'PY'
from rocm.community import record
from rocm.community_runtime import cache_layer
for profile in ('rocm-6.4.4', 'rocm-7.2.1'):
    for index in range(len(record(profile)['layers'])):
        cache_layer(profile, index, '/external/immutable-runtime-cache')
PY
python3 -m rocm.community_runtime stage rocm-6.4.4 \
  --cache /external/immutable-runtime-cache --destination /external/new-6.4.4 \
  --selection llama --budget-bytes 2147483648
python3 -m rocm.community_runtime stage rocm-7.2.1 \
  --cache /external/immutable-runtime-cache --destination /external/new-7.2.1 \
  --selection llama --budget-bytes 2147483648
```

These are explicit partial library views, not assembled containers. The selection
contains observed HIP/BLAS/solver/profiler/COMGR dependencies and gfx900/generic
rocBLAS data. Other architecture kernel files and unrelated MIOpen/FFT libraries
are omitted. RCCL is not part of this llama dependency closure. No dependency
range is inferred from a filename: selected code-object headers are separately
checked, including compressed CCOB payloads. Constructors/JIT/dispatch remain
unexecuted. Reserve and byte budgets remain mandatory; the observed2GiB budget
is not a universal estimate for other images.

The stager uses bounded streaming tar parsing, verified cache bytes and ordered
overlay semantics. Whiteouts remove only generated lower-layer files/virtual
links and preserve same-layer replacements. It never follows image directory
links or runs package hooks. Actual initial failures and final manifests are
indexed in `benchmarks/phase11/deployment.json`. Failed generated payload copies
were removed only after their hashes and failure records were saved; original
layers, ROMs and build outputs were retained.

## Passive ELF verification

Inspect/acquire selected application layers with `python3 -m rocm.oci --help`.
For the pinned llama images, layer9 contains application files and layer10
contains libraries. Use fresh `--artifacts-from IMAGE_METADATA.json --layer N
--destination NEW_DIRECTORY` outputs; no entrypoint runs. Then:

```sh
python3 -m rocm.community_loader 7.2.1 --runtime /external/new-7.2.1 \
  --application /external/application-layer/artifacts \
  --libraries /external/library-layer/artifacts --output /external/new-loader-report
```

The loader checker binds copied ELFs to exact original compressed layer and tar
payload hashes. It verifies that the chosen ROCm layer sequence exactly prefixes
the published llama image, removes unsafe development/CWD RUNPATHs in private
llama copies, retains aliases and executes only trusted readelf and system ld.so
`--list`. AMD libraries remain unchanged. The two observed HIP closures contain
19/21 dependencies for6.4.4/7.2.1, respectively; CLI/server/bench also pass passive
mapping. The7.2.1 dependency chain additionally required librocroller.so.1.
Full relocation, dynamic loading, CPU/GPU initialization and numerical execution
are NOT_RUN. Source inspection shows community version/help parses after backend
loading, so those options were deliberately not executed.

## Attended target commissioning

The owner's intended platform is ASUS X99-A, E5-2680v4 or E5-2690v4 (confirm),
32GB host RAM, initially two MI25s and then three. Record actual CPU, motherboard,
lane allocation, BARs and NUMA topology. x16/x16/x8 is a target to investigate,
not an observed configuration. Aggregate32/48GB remains independent16GB domains.
EVGA1300W and750W labels do not establish a combined usable DC budget or authorize
dual-PSU wiring; independently review connectors, rails, grounding, synchronization,
cooling and per-board electrical envelopes before load.

```sh
python3 -m validation.commission procedure
python3 -m validation.stock discover
python3 -m compute.runtime discover
python3 -m validation.display ACTUAL_PCI_BDF
```

Follow FIRST_BOOT_RUNBOOK.md and PHASE10_PLATFORM.md for each original card's
three independent ROM reads, recovery, cooling/power checks, exact live binding,
monitoring, numerical and sustained Stock baseline. Model execution, runtime
tuning and firmware evaluation remain separately gated. The controlled benchmark
planner/importer in PHASE11_BENCHMARKS.md grants no admission from imported JSON.
