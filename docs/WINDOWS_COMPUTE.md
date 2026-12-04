# Windows native compute collectors

The Phase 6 collector implements native DXGI adapter enumeration, 64-bit
memory capacity and process budget queries, Direct3D 12 shader execution,
and a DirectML FP32 tensor-addition workload. It uses existing Windows SDK
headers and MSVC. No driver or system package is installed.

Build into a new directory outside the checkout.

```powershell
./windows/build-compute.ps1 -OutputDirectory C:/VegaRevive-build
$build = Get-Content C:/VegaRevive-build/build.json -Raw | ConvertFrom-Json
./windows/run-compute.ps1 -Executable $build.executable -ExpectedSha256 $build.executable_sha256 -Probe inventory -OutputPath C:/dxgi.json
```

Inventory records adapter LUID, vendor/device/subsystem/revision, software
adapter status, dedicated VRAM, shared system memory, local and nonlocal
budget, current usage and reservation values. These are actual DXGI
queries. Unavailable temperature, power and utilization remain null.
Shared system memory does not enlarge the card's dedicated HBM2 capacity.
Budget observations do not guarantee that a future allocation will succeed.

Hardware numerical execution requires an exact LUID from that machine's
current inventory and an AMD MI25/WX9100 reference ID. An ambiguous,
missing or non-target device is rejected. LUIDs can change across boots;
the attended board record must independently bind the selected adapter to
MI25-A or MI25-B before each qualification session.

```powershell
./windows/run-compute.ps1 -Executable $build.executable -ExpectedSha256 $build.executable_sha256 -Probe d3d12 -Luid 00000000:00000123 -OutputPath C:/d3d12.json
./windows/run-compute.ps1 -Executable $build.executable -ExpectedSha256 $build.executable_sha256 -Probe directml -Luid 00000000:00000123 -OutputPath C:/directml.json
```

The example LUID is a placeholder. Both workloads verify all 64 FP32
outputs against the same `2*i+1` CPU reference as the Vulkan/OpenCL probes.
DirectML performs addition of two uploaded tensors using a compiled
DirectML operator. The D3D12 path dispatches a separately compiled HLSL
shader. Each performs one warmup followed by three checked repetitions.
Timing includes dispatch, GPU-to-readback copy, fence wait and CPU checking.
It is not a GPU-only throughput or bandwidth measurement.

The wrapper binds executable SHA-256, validates output scope and identity,
enforces a timeout, terminates a timed-out process and refuses to overwrite
an existing evidence file. A software adapter is never selected implicitly.

```powershell
./windows/run-compute.ps1 -Executable $build.executable -ExpectedSha256 $build.executable_sha256 -Probe d3d12 -SoftwareFixture
./tests/windows-compute-smoke.ps1 -BuildDirectory C:/VegaRevive-build
```

The explicit software fixture uses Microsoft's WARP adapter. Its numerical
results remain `CPU_NUMERICAL_PASS`, scope `software_fixture`, with hardware
certification `NOT_RUN`. This is the CI path on a hosted Windows runner.
A successful WARP result does not establish MI25 compatibility.

DirectML loads from System32 by default. If the host lacks that runtime,
`-WithPinnedDirectML` explicitly acquires Microsoft.AI.DirectML 1.15.4 into
the isolated build directory. The original archive, x64 DLL and license
member have fixed SHA-256 values in `runtime-lock.json`. No DLL is installed
system-wide and no driver-signing or security settings change.

```powershell
./windows/build-compute.ps1 -OutputDirectory C:/VegaRevive-build-local-runtime -WithPinnedDirectML
$build = Get-Content C:/VegaRevive-build-local-runtime/build.json -Raw | ConvertFrom-Json
./windows/run-compute.ps1 -Executable $build.executable -ExpectedSha256 $build.executable_sha256 -Probe directml -SoftwareFixture -DirectMLRuntime $build.pinned_directml.path -ExpectedRuntimeSha256 $build.pinned_directml.sha256
```

The optional runtime digest is checked again inside the native process
before loading its absolute local path. Package hashes are observations
of the complete publisher-hosted package; no publisher-published SHA-256
assertion is claimed. The package's license is retained beside the DLL.
Proprietary binaries are not committed to the repository.

A portable result validator is available on Linux and Windows.

```sh
python3 -m windows.compute.report directml.json --backend directml --software-fixture
python3 -m windows.compute.report d3d12.json --backend d3d12 --luid 00000000:00000123 --binary-sha256 EXPECTED_BINARY_SHA256
```

Imported JSON validation establishes only `STATIC_VERIFIED` report
structure and never grants physical certification or hardware-control
authority. Tests reject changed identities, software fallback labeled as
hardware, non-finite measurements, invalid repetitions, inaccurate output
coverage and self-claimed hardware qualification.

ONNX Runtime DirectML execution, native Vulkan Windows build integration,
real MI25 execution, FP16, sustained thermal behavior and multi-device
model execution remain separately tracked work. DirectML device startup
alone is never a model qualification result.

[API and source references](../windows/compute/sources.json) · [Optional runtime lock](../windows/compute/runtime-lock.json)

Read-only Windows performance-counter observations are also available.

```powershell
./windows/compute/telemetry.ps1 -Luid 00000000:00000123
```

The collector selects exact LUID tokens in GPU Engine and GPU Adapter
Memory instances. It retains engine values independently and does not
invent an aggregate utilization percentage. Missing counters, invalid
status, NaN, null and out-of-range percentages remain unavailable.
Temperature and power remain null. English counter names can be absent
on localized installations, which is reported explicitly. These OS
observations require contemporaneous DXGI identity binding and cannot
serve as thermal admission evidence.

The historical PRO17.Q4 catalog and INF membership passed SignTool `/kp`
and Authenticode verification on the recorded Server2025 hosted runner.
The unmodified INF contains a native6860 REV01 rule labeled V320. This is
not evidence of MI25 initialization or Windows11 driver installation.
Actual physical device revision, resources and errors must be collected.
The Server2022 PRO24.Q2 package was additionally inspected and contains no
active6860 matching rule. No driver was installed or altered.

The ONNX collector uses a pinned isolated CPython3.12 environment and a
64-element FP32 Add model generated locally. GPU operation requires live
LUID-to-DXGI-ordinal binding and rejects CPU execution-provider fallback.
Its profiling trace must contain the requested provider for actual nodes.
The explicit CPU reference is a separate mode.

```powershell
py -3.12 -m windows.compute.stage_onnx fetch C:/VegaRevive/cache
py -3.12 -m windows.compute.stage_onnx stage C:/VegaRevive/cache --destination C:/VegaRevive/onnx-env
C:/VegaRevive/onnx-env/Scripts/python.exe -m windows.compute.onnx_add --cpu-reference --output C:/VegaRevive/onnx-cpu
C:/VegaRevive/onnx-env/Scripts/python.exe -m windows.compute.onnx_add --luid LUID --dxgi-binary COLLECTOR --binary-sha256 SHA256 --output NEW_REPORT
```
