#!/usr/bin/env bash
set -euo pipefail
root="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
if [[ $# != 2 ]]; then
    printf '%s\n' 'Usage: hip/build-stability.sh NOBLE_HIP_LAB NEW_OUTPUT_DIRECTORY' >&2
    exit 64
fi
lab="$(realpath -e -- "$1")"
out="$(realpath -m -- "$2")"
if [[ "$out" == "$root" || "$out" == "$root/"* ]]; then exit 64; fi
mkdir -- "$out"
lib="$lab/root/usr/lib/x86_64-linux-gnu"
llvm="$lab/root/usr/lib/llvm-17"
cd -- "$out"
env -u HSA_OVERRIDE_GFX_VERSION LD_LIBRARY_PATH="$lib" \
    timeout --kill-after=3s 180s nice -n 10 "$llvm/bin/clang++" -x hip -O2 -std=c++17 \
    --offload-arch=gfx900 "--rocm-path=$lab/root/usr" \
    "--rocm-device-lib-path=$llvm/lib/clang/17/amdgcn/bitcode" --save-temps=obj \
    "-L$lib" "-Wl,-rpath-link,$lib" "$root/hip/stability.cpp" -lamdhip64 -o "$out/gfx900-stability"
sha256sum gfx900-stability > SHA256SUMS

sha256sum "$root/hip/stability.cpp" "$root/hip/collector_common.hpp" | cut -d ' ' -f 1 > SOURCE-SHA256
