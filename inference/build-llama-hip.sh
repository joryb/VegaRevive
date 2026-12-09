#!/usr/bin/env bash
# Compile only. Does not load a model, probe a GPU or start a server.
set -euo pipefail
root="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
if [[ $# -lt 3 || $# -gt 5 || ! "${4:-gfx900}" =~ ^gfx90[02]$ || ! "${5:-all}" =~ ^(all|backend)$ ]]; then
    echo 'Usage: inference/build-llama-hip.sh PINNED_SOURCE STAGED_DEVEL_PREFIX NEW_OR_OWNED_BUILD [gfx900|gfx902] [all|backend]' >&2
    exit 64
fi
architecture="${4:-gfx900}"
build_target="${5:-all}"
exact_dot="${VEGAREVIVE_MXFP4_EXACT_HIP:-0}"
generic_attention="${VEGAREVIVE_HIP_GENERIC_ATTENTION:-0}"
if [[ ! "$exact_dot" =~ ^[01]$ || ! "$generic_attention" =~ ^[01]$ ]]; then exit 64; fi
if [[ "$architecture" == gfx902 ]]; then generic_attention=1; fi
compiler_tmp_dir="$(python3 - "$root" "$1" "$2" "$3" "$architecture" "$exact_dot" "$build_target" "$generic_attention" <<'PY'
import json,os,sys
from hashlib import sha256
from pathlib import Path
import subprocess
import tempfile
sys.path.insert(0,sys.argv[1])
from rocm.lab import ensure_outside_repo,LabError
from rocm.resources import locations,plan,compiler_tmp_path
repo=Path(sys.argv[1]);source,devel,build=(ensure_outside_repo(Path(p)) for p in sys.argv[2:5])
from rocm.community_audit import LLAMA_COMMIT
legacy=json.loads((repo/'inference/model-lock.json').read_text())['llama_commit']
allowed={LLAMA_COMMIT} if '1' in (sys.argv[6],sys.argv[8]) else {legacy,LLAMA_COMMIT}
observed=subprocess.check_output(['git','-C',str(source),'rev-parse','HEAD'],text=True).strip()
dirty=subprocess.check_output(['git','-C',str(source),'status','--porcelain','--untracked-files=all'])
if observed not in allowed or dirty:raise LabError('clean pinned llama source required')
staging=devel.parent/'STAGING.json';record=json.loads(staging.read_text())
if record.get('wheel_sha256')!='153cfb92551f37f186f1960b94f4631eaf77079ef6fb81d07556a504cd4c622c':raise LabError('matching staged development dependency required')
paths=locations();paths['build']=str(build);paths['tmp']=compiler_tmp_path(build)
admission=plan(paths,dict(build=1024**3,cache=0,artifact=0,tmp=256*1024**2),memory_bytes=1024**3,jobs=1)
if admission['status']!='PASS':raise LabError('build resource reserve blocked')
binding={'schema':1,'source_commit':observed,'source':str(source),'development_prefix':str(devel),
         'development_staging_sha256':sha256(staging.read_bytes()).hexdigest(),'architecture':sys.argv[5]}
if sys.argv[8]=='1':
    binding['generic_attention_profile_sha256']={name:sha256((repo/'inference'/name).read_bytes()).hexdigest()
                                                for name in ('vega-hip-compat.cmake','gfx902-mmvq.h')}
if sys.argv[6]=='1':
    binding['mxfp4_candidate_sha256']={name:sha256((repo/'inference'/name).read_bytes()).hexdigest()
                                     for name in ('mxfp4-hip.cmake','mxfp4-hip.cuh')}
if sys.argv[7]=='backend':
    binding['backend_only']=True
marker=build/'hip-build-binding.json'
if not build.exists():
    build.mkdir(mode=0o700);marker.write_text(json.dumps(binding,indent=2)+'\n')
elif marker.is_symlink() or not marker.is_file() or json.loads(marker.read_text())!=binding:
    raise LabError('existing build is not bound to this source/development pair')
temporary=Path(paths['tmp']);temporary.mkdir(mode=0o700,parents=True,exist_ok=True)
print(tempfile.mkdtemp(prefix='compiler.',dir=temporary))
PY
)"
source_dir="$(realpath -- "$1")"
devel_prefix="$(realpath -- "$2")"
build_dir="$(realpath -- "$3")"
log_dir="$(mktemp -d "$build_dir/logs.XXXXXXXX")"
# Do not inherit architecture spoofing or injected compiler arguments.
unset HSA_OVERRIDE_GFX_VERSION HCC_AMDGPU_TARGET HIPCC_COMPILE_FLAGS_APPEND HIPCC_LINK_FLAGS_APPEND
unset CFLAGS CXXFLAGS CPPFLAGS LDFLAGS HIPFLAGS
export ROCM_PATH="$devel_prefix"
export TMPDIR="$compiler_tmp_dir"
ulimit -v 2097152
backend_flags=()
project_includes=()
if [[ "$generic_attention" == 1 ]]; then
    backend_flags+=(-DGGML_BACKEND_DL=ON -DGGML_HIP_GRAPHS=OFF)
    project_includes+=("$root/inference/vega-hip-compat.cmake")
fi
if [[ "$exact_dot" == 1 ]]; then project_includes+=("$root/inference/mxfp4-hip.cmake"); fi
if (( ${#project_includes[@]} )); then
    include_list="$(IFS=';'; printf '%s' "${project_includes[*]}")"
    backend_flags+=("-DCMAKE_PROJECT_TOP_LEVEL_INCLUDES=$include_list")
fi
targets=(llama-cli llama-bench llama-server)
if [[ "$build_target" == backend ]]; then
    targets=(ggml-hip)
    backend_flags+=(-DGGML_BACKEND_DL=ON -DLLAMA_BUILD_TESTS=OFF -DLLAMA_BUILD_EXAMPLES=OFF -DLLAMA_BUILD_TOOLS=OFF)
fi
cmake -S "$source_dir" -B "$build_dir" \
    -DGGML_HIP=ON -DGGML_VULKAN=OFF -DGGML_NATIVE=OFF \
    "-DCMAKE_HIP_ARCHITECTURES=$architecture" \
    -DCMAKE_HIP_COMPILER="$devel_prefix/llvm/bin/clang++" \
    -DCMAKE_HIP_COMPILER_ROCM_ROOT="$devel_prefix" \
    "-DCMAKE_HIP_FLAGS=--rocm-path=$devel_prefix --rocm-device-lib-path=$devel_prefix/amdgcn/bitcode --hip-path=$devel_prefix" \
    -DCMAKE_PREFIX_PATH="$devel_prefix" -DCMAKE_BUILD_TYPE=Release -DLLAMA_CURL=OFF "${backend_flags[@]}" \
    >"$log_dir/configure.log" 2>&1
nice -n 10 cmake --build "$build_dir" --parallel 1 --target "${targets[@]}" \
    >"$log_dir/build.log" 2>&1
echo "BUILD_PASS: native $architecture compilation; hardware execution NOT_RUN; logs $log_dir"
