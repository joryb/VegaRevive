#!/usr/bin/env bash
set -euo pipefail
root="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
if [[ $# != 5 || ! "$3" =~ ^[0-9]{1,3}$ || ! "$4" =~ ^[0-9a-f]{4}:[0-9a-f]{2}:[01][0-9a-f]\.[0-7]$ || ! "$5" =~ ^[1-9][0-9]{0,12}%?$ ]]; then
    printf '%s\n' 'Usage: hip/run-vram.sh NOBLE_HIP_LAB BUILD_DIRECTORY HIP_INDEX PCI_BDF BYTES_OR_COVERAGE_PERCENT' >&2
    exit 64
fi
if [[ "$5" == *% ]]; then
    value="${5%%%}"
    if (( 10#$value < 1 || 10#$value > 95 )); then exit 64; fi
    allocation=(--coverage "$value")
else
    if (( 10#$5 < 1048576 || 10#$5 > 1099511627776 || 10#$5 % 4 )); then exit 64; fi
    allocation=(--bytes "$5")
fi
if [[ -v HSA_OVERRIDE_GFX_VERSION || ! -r /dev/kfd || ! -w /dev/kfd ]]; then
    printf '%s\n' 'BLOCKED: native architecture and read/write /dev/kfd access required.' >&2
    exit 2
fi
if [[ "${VEGAREVIVE_WATCHDOG_PID:-}" != "$PPID" || ! -f "${VEGAREVIVE_THERMAL_SUPERVISED:-}" ]]; then
    printf '%s\n' 'BLOCKED: run this collector through attended validation.stock supervision.' >&2
    exit 2
fi
lab="$(realpath -e -- "$1")"
build="$(realpath -m -- "$2")"
if [[ "$build" == "$root" || "$build" == "$root/"* ]]; then exit 64; fi
if [[ ! -e "$build" ]]; then "$root/hip/build-vram.sh" "$lab" "$build"; fi
sha256sum "$root/hip/vram.cpp" "$root/hip/collector_common.hpp" | cut -d ' ' -f 1 | cmp - "$build/SOURCE-SHA256"
(cd -- "$build" && sha256sum -c SHA256SUMS >&2)
if [[ -d "$lab/root/usr" ]]; then
    lib="$lab/root/usr/lib/x86_64-linux-gnu"
else
    lib="${VEGAREVIVE_HIP_CORE:-$lab}/lib"
fi
env -u HSA_OVERRIDE_GFX_VERSION LD_LIBRARY_PATH="$lib" OMP_NUM_THREADS=1 \
    timeout --foreground --signal=TERM --kill-after=10s "120s" "$build/gfx900-vram" \
    --device "$3" "$4" "${allocation[@]}"
