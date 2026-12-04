#!/usr/bin/env bash
set -euo pipefail
root="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
if [[ $# != 5 || ! "$3" =~ ^[0-9]{1,3}$ || ! "$4" =~ ^[0-9a-f]{4}:[0-9a-f]{2}:[01][0-9a-f]\.[0-7]$ || ! "$5" =~ ^[1-9][0-9]{0,8}$ ]]; then
    printf '%s\n' 'Usage: hip/run-vram.sh NOBLE_HIP_LAB BUILD_DIRECTORY HIP_INDEX PCI_BDF BYTES_1048576_TO_268435456' >&2
    exit 64
fi
if (( 10#$5 < 1048576 || 10#$5 > 268435456 || 10#$5 % 4 )); then exit 64; fi
if [[ -v HSA_OVERRIDE_GFX_VERSION || ! -r /dev/kfd || ! -w /dev/kfd ]]; then
    printf '%s\n' 'BLOCKED: native architecture and read/write /dev/kfd access required.' >&2
    exit 2
fi
lab="$(realpath -e -- "$1")"
build="$(realpath -m -- "$2")"
if [[ "$build" == "$root" || "$build" == "$root/"* ]]; then exit 64; fi
if [[ ! -e "$build" ]]; then "$root/hip/build-vram.sh" "$lab" "$build"; fi
sha256sum "$root/hip/vram.cpp" "$root/hip/collector_common.hpp" | cut -d ' ' -f 1 | cmp - "$build/SOURCE-SHA256"
(cd -- "$build" && sha256sum -c SHA256SUMS >&2)
env -u HSA_OVERRIDE_GFX_VERSION LD_LIBRARY_PATH="$lab/root/usr/lib/x86_64-linux-gnu" OMP_NUM_THREADS=1 \
    timeout --foreground --signal=TERM --kill-after=10s "120s" "$build/gfx900-vram" \
    --device "$3" "$4" --bytes "$5"
