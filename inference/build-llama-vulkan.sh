#!/usr/bin/env bash
set -euo pipefail
root="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
if [[ $# -ne 1 ]]; then
    printf '%s\n' 'Usage: inference/build-llama-vulkan.sh NEW_WORK_DIRECTORY | --check' >&2
    exit 64
fi
missing=()
for cmd in git cmake c++ glslc python3 pkg-config; do
    command -v "$cmd" >/dev/null || missing+=("$cmd")
done
if ((${#missing[@]})); then
    printf 'BLOCKED: missing build prerequisites: %s\n' "${missing[*]}" >&2
    exit 2
fi
if ! pkg-config --exists vulkan; then
    printf '%s\n' 'BLOCKED: Vulkan development headers and loader are required.' >&2
    exit 2
fi
if [[ "$1" == --check ]]; then
    printf '%s\n' 'PASS: build prerequisites detected. Hardware support is checked separately.'
    exit 0
fi
readarray -t source < <(python3 - "$root/rocm/candidates.json" <<'PY'
import json
import sys
with open(sys.argv[1]) as f:
    data = json.load(f)
item = next(entry for entry in data["candidates"] if entry["name"] == "llama.cpp Vulkan")
print(item["repository"])
print(item["commit"])
PY
)
[[ ${#source[@]} -eq 2 ]]
mkdir -- "$1"
work="$(cd -- "$1" && pwd)"
git init -q "$work/source"
git -C "$work/source" fetch --depth 1 "${source[0]}" "${source[1]}"
git -C "$work/source" checkout -q --detach FETCH_HEAD
[[ "$(git -C "$work/source" rev-parse HEAD)" == "${source[1]}" ]]
cmake -S "$work/source" -B "$work/build" -DGGML_VULKAN=ON -DCMAKE_BUILD_TYPE=Release
cmake --build "$work/build" --parallel 2 --target llama-cli llama-server llama-bench llama-quantize
bin="$work/build/bin"
c++ -O2 -I"$work/source/ggml/include" "$root/inference/vulkan_devices.cpp" \
    -o "$bin/vr-vulkan-devices" -L"$bin" '-Wl,-rpath,$ORIGIN' -lggml -lggml-base
