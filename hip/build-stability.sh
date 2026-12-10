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
if [[ -d "$lab/root/usr" ]]; then
    prefix="$lab/root/usr"
    lib="$prefix/lib/x86_64-linux-gnu"
    compiler="$prefix/lib/llvm-17/bin/clang++"
    bitcode="$prefix/lib/llvm-17/lib/clang/17/amdgcn/bitcode"
    link=(-lamdhip64)
else
    prefix="$lab"
    lib="$prefix/lib"
    compiler="$prefix/lib/llvm/bin/clang++"
    bitcode="$prefix/amdgcn/bitcode"
    link=(-l:libamdhip64.so.7 -fno-rtlib-add-rpath)
fi
cd -- "$out"
env -u HSA_OVERRIDE_GFX_VERSION LD_LIBRARY_PATH="$lib" \
    timeout --kill-after=3s 180s nice -n 10 "$compiler" -x hip -O2 -std=c++17 \
    --offload-arch=gfx900 "--rocm-path=$prefix" \
    "--rocm-device-lib-path=$bitcode" --save-temps=obj \
    "-L$lib" "-Wl,-rpath-link,$lib" "$root/hip/stability.cpp" "${link[@]}" -o "$out/gfx900-stability"
sha256sum gfx900-stability > SHA256SUMS

sha256sum "$root/hip/stability.cpp" "$root/hip/collector_common.hpp" | cut -d ' ' -f 1 > SOURCE-SHA256
