#!/usr/bin/env bash
# Ubuntu x86_64, user-local. No model or GPU driver acquisition.
set -euo pipefail
umask 077
dest=$(realpath -m "${1:?new installation directory required}")
here=$(cd "$(dirname "$0")" && pwd)
mkdir -p "$(dirname "$dest")"
[[ ! -e $dest && ! -L $dest ]]
tmp=$(mktemp -d "$(dirname "$dest")/.h3.XXXXXXXX")
trap 'rm -rf -- "$tmp"' EXIT
cd "$tmp"
curl -fLsS --retry 3 https://github.com/leejet/stable-diffusion.cpp/releases/download/master-1248-c48ce01/sd-master-c48ce01-bin-Linux-Ubuntu-24.04-x86_64-vulkan.zip -o sd.zip
echo "1941732181fdeef66f864571ccbb2959dccc5eb9099307fba202a01e906bc79f  sd.zip" | sha256sum -c -
unzip -q sd.zip 'sd-cli' '*.so*' -d engine
chmod u+x engine/sd-cli
git init -q ggml
git -C ggml fetch -q --depth 1 https://github.com/leejet/ggml.git 5db9ef67837ac4595b7d1470ef8070bf6c69b0f3
git -C ggml checkout -q --detach 5db9ef67837ac4595b7d1470ef8070bf6c69b0f3
g++ -std=c++17 -Iggml/include "$here/vulkan_devices.cpp" -Lengine -Wl,-rpath,'$ORIGIN' -lggml -lggml-base -o engine/vr-compute-devices
g++ -std=c++17 -Iggml/include "$here/h3_probe.cpp" -Lengine -Wl,-rpath,'$ORIGIN' -lggml -lggml-base -o engine/vr-h3-probe
engine/sd-cli --version
engine/vr-compute-devices
mv -T engine "$dest"
