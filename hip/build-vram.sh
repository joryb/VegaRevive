#!/usr/bin/env bash
set -euo pipefail
root="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
if [[ $# != 2 ]]; then
    printf '%s\n' 'Usage: hip/build-vram.sh NOBLE_HIP_LAB NEW_OUTPUT_DIRECTORY' >&2
    exit 64
fi
lab="$(realpath -e -- "$1")"
out="$(realpath -m -- "$2")"
if [[ "$out" == "$root" || "$out" == "$root/"* ]]; then exit 64; fi
mkdir -- "$out"
link_flags=()
if [[ -d "$lab/root/usr" ]]; then
    prefix="$lab/root/usr"
    lib="$prefix/lib/x86_64-linux-gnu"
    compiler="$prefix/lib/llvm-17/bin/clang++"
    bitcode="$prefix/lib/llvm-17/lib/clang/17/amdgcn/bitcode"
    hip_link=-lamdhip64
else
    # TheRock development prefix may pair with a separately relocated core.
    prefix="$lab"
    core="${VEGAREVIVE_HIP_CORE:-$prefix}"
    lib="$core/lib"
    compiler="$core/lib/llvm/bin/clang++"
    bitcode="$prefix/amdgcn/bitcode"
    hip_link=-l:libamdhip64.so.7
    link_flags+=(-fno-rtlib-add-rpath)
fi
cd -- "$out"
env -u HSA_OVERRIDE_GFX_VERSION LD_LIBRARY_PATH="$lib" \
    timeout --kill-after=3s 180s nice -n 10 "$compiler" -x hip -O2 -std=c++17 \
    --offload-arch=gfx900 "--rocm-path=$prefix" \
    "--rocm-device-lib-path=$bitcode" --save-temps=obj \
    "-L$lib" "-Wl,-rpath-link,$lib" "${link_flags[@]}" "$root/hip/vram.cpp" "$hip_link" -o "$out/gfx900-vram"
sha256sum gfx900-vram > SHA256SUMS

sha256sum "$root/hip/vram.cpp" "$root/hip/collector_common.hpp" | cut -d ' ' -f 1 > SOURCE-SHA256
