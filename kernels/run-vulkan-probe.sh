#!/usr/bin/env bash
set -euo pipefail
root="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
if [[ $# -lt 1 || $# -gt 2 ]] || [[ "$1" != --cpu-fixture && ! "$1" =~ ^[0-9a-f]{4}:[0-9a-f]{2}:[0-9a-f]{2}\.[0-7]$ ]]; then
    printf '%s\n' 'Usage: kernels/run-vulkan-probe.sh AMD_PCI_BDF|--cpu-fixture [TIMED_REPEATS_3_TO_50]' >&2
    exit 64
fi
if [[ $# == 2 && ! "$2" =~ ^([3-9]|[1-4][0-9]|50)$ ]]; then
    printf '%s\n' 'Timed repeats must be 3 to 50.' >&2
    exit 64
fi
if ! command -v glslc >/dev/null || ! pkg-config --exists vulkan; then
    printf '%s\n' 'BLOCKED: glslc and Vulkan development kit required.' >&2
    exit 2
fi
build="$(mktemp -d)"
trap 'rm -rf -- "$build"' EXIT
glslc --target-env=vulkan1.1 "$root/vulkan_probe.comp" -o "$build/probe.spv"
read -ra flags <<<"$(pkg-config --cflags --libs vulkan)"
c++ -std=c++17 -O2 "$root/vulkan_probe.cpp" -o "$build/probe" "${flags[@]}"
timeout --foreground --kill-after=2s 30s "$build/probe" "$build/probe.spv" "$@"
