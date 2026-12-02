#!/usr/bin/env bash
set -euo pipefail
root="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
if [[ $# -ne 1 ]]; then
    printf '%s\n' 'Usage: kernels/check-gfx900-object.sh NEW_OUTPUT_DIRECTORY' >&2
    exit 64
fi
mkdir -- "$1"
clang --target=amdgcn-amd-amdhsa -mcpu=gfx900 -nogpulib -x cl -cl-std=CL1.2 -O2 -c \
    "$root/gfx900_probe.cl" -o "$1/gfx900-probe.o"
llvm-readelf -h -s "$1/gfx900-probe.o" > "$1/elf.txt"
rg -q '^  Machine: +EM_AMDGPU$' "$1/elf.txt"
rg -q '^  Flags: .*[, ]gfx900([, ]|$)' "$1/elf.txt"
clang --version > "$1/clang.txt"
sha256sum "$1/gfx900-probe.o" > "$1/sha256.txt"
printf '%s\n' 'PASS: native gfx900 relocatable object. Runtime dispatch NOT_RUN.'
