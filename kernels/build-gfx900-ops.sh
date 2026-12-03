#!/usr/bin/env bash
set -euo pipefail
root="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
if [[ $# != 2 ]]; then
    printf '%s\n' 'Usage: build-gfx900-ops.sh HIP_LAB NEW_OUTPUT_DIRECTORY' >&2
    exit 64
fi
lab="$(realpath -e -- "$1")"
out="$(realpath -m -- "$2")"
if [[ "$out" == "$root" || "$out" == "$root/"* ]]; then
    printf '%s\n' 'Use a build directory outside the source tree.' >&2
    exit 64
fi
mkdir -- "$out"
cd -- "$out"
lib="$lab/root/usr/lib/x86_64-linux-gnu"
llvm="$lab/root/usr/lib/llvm-17"
env -u HSA_OVERRIDE_GFX_VERSION LD_LIBRARY_PATH="$lib" PATH="$lab/root/usr/bin:/usr/bin:/bin" \
  timeout --kill-after=3s 120s nice -n 10 "$llvm/bin/clang++" -x hip --offload-arch=gfx900 -O2 \
  "--rocm-path=$lab/root/usr" "--rocm-device-lib-path=$llvm/lib/clang/17/amdgcn/bitcode" \
  --save-temps=obj "-L$lib" "-Wl,-rpath-link,$lib" "$root/kernels/gfx900_ops.cpp" -lamdhip64 -o "$out/gfx900-ops"
