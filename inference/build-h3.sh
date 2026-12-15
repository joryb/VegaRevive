#!/usr/bin/env bash
set -euo pipefail
backend=${1:?cpu, vulkan or hip}
work=$(realpath -m "${2:?external build directory}")
rev=c48ce0100162b7ee95638844b5d21602b5f7f4fc
src=$work/sd
mkdir -p "$work"
if [[ ! -d $src/.git ]]; then
  git init -q "$src"
  git -C "$src" fetch --depth 1 https://github.com/leejet/stable-diffusion.cpp.git "$rev"
  git -C "$src" checkout --detach "$rev"
fi
[[ $(git -C "$src" rev-parse HEAD) == "$rev" ]]
git -C "$src" submodule update --init --depth 1 ggml
# Give the supervisor an unambiguous mapping from this build's own GGML registry.
python3 - "$src/src/core/util.cpp" <<'PY'
from pathlib import Path
import sys
p=Path(sys.argv[1])
s=p.read_text()
old='oss << (name ? name : "")'
new='''struct ggml_backend_dev_props vr_props{};
        ggml_backend_dev_get_props(dev, &vr_props);
        oss << (vr_props.device_id ? vr_props.device_id : "-") << '\\t' << (name ? name : "")'''
if new not in s:
    if s.count(old)!=1: raise SystemExit('device listing changed')
    p.write_text(s.replace(old,new))
PY
cp "$(dirname "$0")/h3_probe.cpp" "$src/examples/cli/vr_h3_probe.cpp"
if ! grep -q 'add_executable(vr-h3-probe' "$src/examples/cli/CMakeLists.txt"; then
cat >> "$src/examples/cli/CMakeLists.txt" <<'CMAKE'

add_executable(vr-h3-probe vr_h3_probe.cpp)
target_link_libraries(vr-h3-probe PRIVATE ggml)
target_compile_features(vr-h3-probe PRIVATE cxx_std_17)
CMAKE
fi
flags=()
case $backend in
  vulkan) flags=(-DSD_VULKAN=ON);;
  hip)
    r=${ROCM_PATH:?set ROCM_PATH to the isolated development SDK}
    flags=(-DSD_HIPBLAS=ON -DCMAKE_HIP_ARCHITECTURES=gfx900 -DGPU_TARGETS=gfx900
      "-DCMAKE_HIP_COMPILER=$r/llvm/bin/clang++" "-DCMAKE_HIP_COMPILER_ROCM_ROOT=$r"
      "-DCMAKE_PREFIX_PATH=$r" "-DCMAKE_HIP_FLAGS=--rocm-path=$r --rocm-device-lib-path=$r/amdgcn/bitcode --hip-path=$r");;
  cpu) ;;
  *) exit 64;;
esac
b=${H3_BUILD_DIR:-$work/build-$backend}
cmake -S "$src" -B "$b" -G Ninja -DCMAKE_BUILD_TYPE=Release -DSD_OPENSSL=OFF -DSD_WEBP=OFF -DSD_WEBM=OFF "${flags[@]}"
cmake --build "$b" --target vr-h3-probe sd-cli -j "${JOBS:-1}"
"$b/bin/sd-cli" --list-devices
