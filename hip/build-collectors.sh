#!/usr/bin/env bash
set -euo pipefail
root="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
if [[ $# != 2 && $# != 3 ]]; then
    printf '%s\n' 'Usage: hip/build-collectors.sh HIP_LAB_OR_PREFIX NEW_OUTPUT_DIRECTORY [RCCL_LIBRARY_DIRECTORY]' >&2
    exit 64
fi
lab="$(realpath -e -- "$1")"
out="$(realpath -m -- "$2")"
if [[ "$out" == "$root" || "$out" == "$root/"* ]]; then
    printf '%s\n' 'Build outside the source tree.' >&2
    exit 64
fi
if [[ -d "$lab/root/usr" ]]; then
    prefix="$lab/root/usr"
    lib="$prefix/lib/x86_64-linux-gnu"
    llvm="$prefix/lib/llvm-17"
else
    prefix="$lab"
    lib="$prefix/lib"
    llvm="$prefix/lib/llvm"
fi
if [[ $# == 3 ]]; then
    rccl="$(realpath -e -- "$3")"
    required="$(readelf -d "$rccl/librccl.so.1" | sed -n 's/.*Shared library: \[\(libamdhip64\.so\.[0-9]*\)\].*/\1/p')"
    if [[ -z "$required" || ! -f "$lib/$required" ]]; then
        printf '%s\n' 'BLOCKED: RCCL and the selected HIP runtime must use the same required SONAME.' >&2
        exit 2
    fi
fi
mkdir -- "$out"
cd -- "$out"
hip_link="-lamdhip64"
if [[ ! -f "$lib/libamdhip64.so" && -f "$lib/libamdhip64.so.7" ]]; then hip_link="-l:libamdhip64.so.7"; fi
link=("-L$lib" "-Wl,-rpath-link,$lib")
env -u HSA_OVERRIDE_GFX_VERSION LD_LIBRARY_PATH="$lib" \
    timeout --kill-after=3s 120s nice -n 10 "$llvm/bin/clang++" -O2 -std=c++17 \
    -D__HIP_PLATFORM_AMD__ "-I$prefix/include" "${link[@]}" \
    "$root/hip/transfers.cpp" "$hip_link" -o "$out/hip-transfers"
if [[ $# == 3 ]]; then
    env -u HSA_OVERRIDE_GFX_VERSION LD_LIBRARY_PATH="$lib:$rccl" \
        timeout --kill-after=3s 120s nice -n 10 "$llvm/bin/clang++" -O2 -std=c++17 \
        -D__HIP_PLATFORM_AMD__ "-I$prefix/include" "${link[@]}" \
        "$root/hip/rccl_probe.cpp" "$hip_link" -ldl -o "$out/rccl-probe"
fi
sha256sum hip-transfers > SHA256SUMS
if [[ -f rccl-probe ]]; then sha256sum rccl-probe >> SHA256SUMS; fi
