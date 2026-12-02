#!/usr/bin/env bash
set -euo pipefail
root="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
if [[ $# -lt 1 || $# -gt 2 || ! "$1" =~ ^[0-9]+$ || ( $# -eq 2 && ! "$2" =~ ^[0-9a-f]{4}:[0-9a-f]{2}:[0-9a-f]{2}\.[0-7]$ ) ]]; then
    printf '%s\n' 'Usage: hip/run-smoke.sh DEVICE_INDEX [EXPECTED_PCI_BDF]' >&2
    exit 64
fi
if [[ -v HSA_OVERRIDE_GFX_VERSION ]]; then
    printf '%s\n' 'BLOCKED: unset HSA_OVERRIDE_GFX_VERSION before running native validation.' >&2
    exit 2
fi
if ! command -v hipcc >/dev/null || [[ ! -r /dev/kfd || ! -w /dev/kfd ]]; then
    printf '%s\n' 'BLOCKED: hipcc and read/write access to /dev/kfd are required.' >&2
    exit 2
fi
build="$(mktemp -d)"
trap 'rm -rf -- "$build"' EXIT
hipcc -O2 -std=c++17 --offload-arch=gfx900 "$root/gfx900_smoke.cpp" -o "$build/gfx900_smoke"
"$build/gfx900_smoke" "$@"
