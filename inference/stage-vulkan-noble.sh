#!/usr/bin/env bash
set -euo pipefail
root="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
if [[ $# -ne 1 ]]; then
    printf '%s\n' 'Usage: inference/stage-vulkan-noble.sh NEW_WORK_DIRECTORY' >&2
    exit 64
fi
if [[ "$(dpkg --print-architecture)" != amd64 ]] || ! rg -q '^VERSION_ID="?24\.04"?$' /etc/os-release \
        || ! rg -q '^ID=ubuntu$' /etc/os-release; then
    printf '%s\n' 'BLOCKED: this package lock is for Ubuntu 24.04 amd64.' >&2
    exit 2
fi
mkdir -- "$1"
work="$(cd -- "$1" && pwd)"
(
    cd "$work"
    apt-get download glslc=2023.8-1build1 libshaderc1=2023.8-1build1 \
        libvulkan-dev=1.3.275.0-1build1 libvulkan1=1.3.275.0-1build1 \
        spirv-headers=1.6.1+1.4.309.0-1~ubuntu0.24.04.2
    sha256sum --check "$root/vulkan-noble.sha256"
    while read -r digest package; do
        dpkg-deb -x -- "$package" sysroot
    done < "$root/vulkan-noble.sha256"
    vrroot="$work/sysroot"
    export PATH="$vrroot/usr/bin:$PATH"
    export LD_LIBRARY_PATH="$vrroot/usr/lib/x86_64-linux-gnu"
    export PKG_CONFIG_SYSROOT_DIR="$vrroot"
    export PKG_CONFIG_PATH="$vrroot/usr/lib/x86_64-linux-gnu/pkgconfig"
    export CMAKE_PREFIX_PATH="$vrroot/usr"
    export Vulkan_ROOT="$vrroot/usr"
    export CMAKE_GENERATOR=Ninja
    "$root/build-llama-vulkan.sh" "$work/llama-vulkan"
) 2>&1 | tee "$work/build.log"
