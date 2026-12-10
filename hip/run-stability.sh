#!/usr/bin/env bash
set -euo pipefail
root="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
if [[ $# != 5 || ! "$3" =~ ^[0-9]{1,3}$ || ! "$4" =~ ^[0-9a-f]{4}:[0-9a-f]{2}:[01][0-9a-f]\.[0-7]$ || ! "$5" =~ ^[1-9][0-9]{0,4}$ ]]; then
    printf '%s\n' 'Usage: hip/run-stability.sh NOBLE_HIP_LAB BUILD_DIRECTORY HIP_INDEX PCI_BDF SECONDS_1_TO_86400' >&2
    exit 64
fi
if (( 10#$5 > 86400 )); then exit 64; fi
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
if [[ ! -e "$build" ]]; then "$root/hip/build-stability.sh" "$lab" "$build"; fi
sha256sum "$root/hip/stability.cpp" "$root/hip/collector_common.hpp" | cut -d ' ' -f 1 | cmp - "$build/SOURCE-SHA256"
(cd -- "$build" && sha256sum -c SHA256SUMS >&2)
limit="$((10#$5 + 30))"
if [[ -d "$lab/root/usr" ]]; then lib="$lab/root/usr/lib/x86_64-linux-gnu"; else lib="$lab/lib"; fi
env -u HSA_OVERRIDE_GFX_VERSION LD_LIBRARY_PATH="$lib" OMP_NUM_THREADS=1 \
    timeout --foreground --signal=TERM --kill-after=10s "${limit}s" "$build/gfx900-stability" \
    --device "$3" "$4" --seconds "$5"
