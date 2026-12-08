"""Offline source provenance and independently authored gfx900 MXFP4 experiment.

Never imports a downloaded module or loads a downloaded shared library. The
optional experiment executes only the operator-selected compiler and our small
CPU harness. Static success cannot qualify a community image for production.
"""
import argparse
import json
from pathlib import Path
import re
import subprocess
from collections import Counter

from .lab import LabError, ensure_outside_repo, hash_file, verify_file
from .inventory import elf_code_object, linked_library

ROOT = Path(__file__).resolve().parents[1]
COMMUNITY_COMMIT = '0d2927aeaa88b015471d2cb3c6879c17ee30d774'
LLAMA_COMMIT = 'c08d28d08871715fd68accffaeeb76ddcaede658'
SOURCE_PATHS = (
    '.gitmodules', 'rocm/rocm.Dockerfile', 'rocm/toolbox.rocm.Dockerfile',
    'rocm-tensile/rocm-tensile.Dockerfile', 'pytorch/torch.Dockerfile',
    'llama.cpp/toolbox.llama.Dockerfile', 'vllm/toolbox.vllm.Dockerfile',
    'vllm/preset.0.19.1-rocm-7.2.1-aiinfos.sh',
    'vllm/build-context/patch/ai-infos_triton-gfx906/v3.6.0+gfx906.patch',
    'vllm/build-context/patch/ai-infos_vllm-gfx906-mobydick/2abb7c4b.patch',
)


def run(args, *, timeout=120):
    result = subprocess.run([str(x) for x in args], capture_output=True, text=True, timeout=timeout)
    if result.returncode:
        raise LabError(f'{Path(str(args[0])).name} failed ({result.returncode}): {result.stderr[-2000:]}')
    return result.stdout


def identity(path):
    path = Path(path)
    if path.is_symlink() or not path.is_file():
        raise LabError(f'regular evidence file required: {path.name}')
    return {'path': str(path), 'bytes': path.stat().st_size, 'sha256': hash_file(path)}


def acquisitions(directory):
    """Verify successful retained acquisitions; preserve failed URL boundaries."""
    directory = Path(directory)
    records = []
    for name in ('acquisitions.json', 'fork-acquisitions.json', 'startup-acquisitions.json', 'origin-acquisitions.json'):
        manifest = directory / name
        if not manifest.exists():
            records.append({'manifest': name, 'status': 'NOT_AVAILABLE'})
            continue
        if manifest.is_symlink() or manifest.stat().st_size > 1024*1024:
            raise LabError('bounded regular acquisition manifest required')
        rows = json.loads(manifest.read_text())
        if not isinstance(rows, list) or len(rows) > 128:
            raise LabError('bounded acquisition record list required')
        for row in rows:
            if not isinstance(row, dict) or row.get('status') not in ('PASS', 'FAILED'):
                raise LabError('invalid acquisition record')
            if not re.fullmatch(r'[a-z0-9-]+', row.get('name', '')):
                raise LabError('invalid acquisition evidence name')
            if row.get('status') == 'PASS':
                if type(row.get('bytes')) != int or not 1 <= row['bytes'] <= 2*1024*1024:
                    raise LabError('bounded retained source acquisition required')
                verify_file(directory / row['name'], row)
            records.append(dict(row, manifest=name))
    return records


def fork_origins(sources, records):
    required = {'triton-branch': '82957a511217fdfefea434c05ee2c21aa78622ac',
                'vllm-commit': '2abb7c4b0c71e4fdcd93e98dbe3d0240d20cd5a8',
                'fa-commit': '0ac8e77b2a6cf773ecf17bc486e1a11fe1e066e0'}
    available = {row.get('name') for row in records if row.get('status') == 'PASS'}
    if not required.keys() <= available:
        return {'status': 'NOT_AVAILABLE', 'missing_acquisitions': sorted(required.keys() - available)}
    for name, commit in required.items():
        document = json.loads((Path(sources)/name).read_text())
        if document.get('sha') != commit:
            raise LabError('retained fork origin differs from audited source snapshot')
    return {
        'status': 'PASS',
        'triton': {'branch': 'v3.6.0+gfx906', 'observed_commit': required['triton-branch'],
                   'parent': 'b9e30e974a40501d560602303522195a801b0c5d',
                   'mechanism': 'VEGA20 gfx906 target classification and lowering policy',
                   'original_image_build_resolution': 'UNKNOWN'},
        'vllm': {'requested_commit': required['vllm-commit'],
                 'tip_commit_mechanism': 'Gemma3 FP16 clamps and removal from unsupported-FP16 model list',
                 'full_fork_delta': 'NOT_ESTABLISHED'},
        'flash_attention': {'requested_commit': required['fa-commit'],
                            'tip_commit_mechanism': 'Fallback prefill BLOCK_N 64 to 16, waves_per_eu 2 to 1; BLOCK_M stays 64',
                            'full_fork_delta': 'NOT_ESTABLISHED'},
    }


def source_audit(community, sources):
    community = Path(community).resolve()
    commit = run(['git', '-C', community, 'rev-parse', 'HEAD']).strip()
    if commit != COMMUNITY_COMMIT:
        raise LabError('community checkout differs from audited immutable commit')
    # Content must match the pinned tree, including files not selected below.
    if run(['git', '-C', community, 'status', '--porcelain', '--untracked-files=no']).strip():
        raise LabError('tracked community source differs from pinned tree')
    files = [dict(identity(community / p), relative_path=p) for p in SOURCE_PATHS]
    gitlink = run(['git', '-C', community, 'ls-tree', 'HEAD', 'llama.cpp/submodules/llama.cpp']).split()
    if len(gitlink) < 3 or gitlink[2] != LLAMA_COMMIT:
        raise LabError('unexpected llama submodule source pin')
    license_names = sorted(p.name for p in community.iterdir()
                           if p.is_file() and re.match(r'(?i)^(licen[cs]e|copying|notice)(\.|$)', p.name))
    records = acquisitions(sources)
    return {
        'schema': 1, 'status': 'PASS', 'scope': 'PINNED_SOURCE_AND_RETAINED_ACQUISITIONS',
        'repository': 'https://github.com/kyuz0/mi25-gfx900-ai-toolboxes',
        'commit': commit, 'llama_commit': LLAMA_COMMIT, 'files': files, 'acquisitions': records,
        'root_license_files': license_names,
        'observed_fork_origins': fork_origins(sources, records),
        'license_clearance': 'NOT_ESTABLISHED', 'community_code_copied': False,
        'hardware_execution': 'NOT_RUN', 'production_qualified': False,
        'mechanisms': [
            {'component': 'rocBLAS/Tensile', 'kind': 'NATIVE_TARGET_REBUILD',
             'evidence': 'rocm/rocm.Dockerfile', 'detail': 'Matching ROCm tags; rmake --architecture gfx900 and local Tensile.'},
            {'component': 'RCCL', 'kind': 'NATIVE_TARGET_REBUILD',
             'evidence': 'rocm/rocm.Dockerfile', 'detail': 'Matching ROCm tag; install --amdgpu_targets gfx900.'},
            {'component': 'PyTorch', 'kind': 'NATIVE_TARGET_REBUILD',
             'evidence': 'pytorch/torch.Dockerfile', 'detail': 'PYTORCH_ROCM_ARCH=gfx900; HIPify then wheel; bundled FA/memory-efficient attention disabled.'},
            {'component': 'llama.cpp', 'kind': 'NATIVE_TARGET_REBUILD',
             'evidence': 'llama.cpp/toolbox.llama.Dockerfile', 'detail': 'Pinned upstream submodule; GGML_HIP and AMDGPU_TARGETS=gfx900; dynamic CPU variants.'},
            {'component': 'Triton local patch', 'kind': 'TARGET_CLASSIFICATION_AND_LOWERING_POLICY',
             'evidence': SOURCE_PATHS[-2], 'detail': 'Adds VEGA10 for gfx900/gfx902, wave64 and direct-LDS policy; does not create matrix-core instructions.'},
            {'component': 'vLLM local patch', 'kind': 'DEPENDENCY_CHECK_RELAXATION',
             'evidence': SOURCE_PATHS[-1], 'detail': 'Relaxes torch==2.10.0 to >=2.10.0 and removes amdsmi upper bound; not a native kernel implementation.'},
            {'component': 'vLLM Dockerfile edits', 'kind': 'TARGET_ADMISSION_AND_LDS_TILING',
             'evidence': 'vllm/toolbox.vllm.Dockerfile', 'detail': 'Broadens gfx906 CMake strings to gfx900;gfx906; sets prefix_prefill BLOCK_M=64. Full fork delta and actual LDS use remain unverified.'},
        ],
        'limitations': [
            'Root license search is bounded to root files. Nested licenses do not establish terms for the whole community repository.',
            'Successful license acquisition identifies a file at its recorded revision, not license clearance for all transitive dependencies.',
            'Recipe source pin does not prove the published image was built from that source; image-to-source correspondence remains unknown.',
            'Earlier fork comparison URLs that returned 404 are preserved; the resolved Triton parent-to-tip comparison is narrower than a full upstream/fork audit.',
            'No GPU throughput or correctness measurement is implied by native architecture targets.',
        ],
    }


def assembly_metrics(assembly, name):
    # Limit counts to the entry kernel, excluding clang's secondary OCL helper.
    pattern = rf'(?m)^{re.escape(name)}:.*?^\.Lfunc_end\d+:.*?(?=^\s*\.protected|\Z)'
    match = re.search(pattern, assembly, re.S | re.M)
    if not match:
        raise LabError(f'entry kernel missing: {name}')
    body = match.group(0)
    result = {}
    for key, expression in (
        ('code_bytes', r'codeLenInByte = (\d+)'),
        ('vgprs', r'NumVgprs: (\d+)'),
        ('scratch_bytes_per_workitem', r'ScratchSize: (\d+)'),
    ):
        found = re.search(expression, body)
        if not found:
            raise LabError(f'compiler did not report {key} for {name}')
        result[key] = int(found.group(1))
    result['v_perm_b32'] = len(re.findall(r'(?m)^\s*v_perm_b32\b', body))
    result['forbidden_matrix_instructions'] = len(re.findall(r'(?m)^\s*v_(?:mfma|wmma)', body))
    return result


def compare_libraries(older, newer):
    """Rehash corresponding library names and inventory actual fatbins offline."""
    directories = [Path(older), Path(newer)]
    manifests = []
    inventories = []
    for directory in directories:
        rows = json.loads((directory/'all-llama-artifacts.json').read_text())
        table = {}
        for row in rows:
            name = row['path']
            if name != Path(name).name or name in table:
                raise LabError('unique flat library names required')
            verify_file(directory/'all-llama-artifacts'/name, row)
            table[name] = row
        manifests.append(table)
        inventories.append(linked_library(directory/'all-llama-artifacts/libggml-hip.so'))
    a, b = manifests
    common = sorted(a.keys() & b.keys())
    digests = [Counter(r['sha256'] for r in inventory['code_objects']) for inventory in inventories]
    return {'schema': 1, 'status': 'PASS', 'scope': 'ACTUAL_OFFLINE_LIBRARY_COMPARISON',
            'directories': [str(p) for p in directories],
            'matched_library_names': len(common),
            'identical_libraries': [name for name in common if a[name]['sha256'] == b[name]['sha256']],
            'different_libraries': [name for name in common if a[name]['sha256'] != b[name]['sha256']],
            'unmatched_libraries': sorted(a.keys() ^ b.keys()),
            'linked_libraries': [{k: row[k] for k in ('file_sha256', 'file_bytes', 'bundle_count', 'architectures', 'all_native_gfx900')}
                                 for row in inventories],
            'identical_code_object_digests_order_independent': sum((digests[0] & digests[1]).values()),
            'hardware_execution': 'NOT_RUN', 'source_correspondence': 'NOT_ESTABLISHED',
            'limitations': ['A different digest does not establish different numerical behavior.',
                            'Object digest overlap uses multisets, not index correspondence.',
                            'This inventory does not align every kernel function across compiler versions.']}


def kernel_experiment(compiler, host_compiler, output):
    output = ensure_outside_repo(Path(output))
    output.mkdir()  # A prior result must never be silently overwritten.
    compiler = Path(compiler).resolve(strict=True)
    host_compiler = Path(host_compiler).resolve(strict=True)
    common = [compiler, '--target=amdgcn-amd-amdhsa', '-mcpu=gfx900', '-nogpulib',
              '-x', 'cl', '-cl-std=CL1.2', '-O2', ROOT/'kernels/mxfp4_unpack.cl']
    commands = [common + ['-S', '-o', output/'mxfp4.s'],
                common + ['-c', '-o', output/'mxfp4.o'],
                [host_compiler, '-std=c++17', '-O2', ROOT/'kernels/mxfp4_unpack_verify.cpp', '-o', output/'verify']]
    for command in commands:
        run(command)
    cpu = json.loads(run([output/'verify']))
    if cpu.get('status') != 'PASS' or cpu.get('exhaustive_four_nibble_patterns') != 65536:
        raise LabError('CPU exhaustive equivalence failed')
    assembly = (output/'mxfp4.s').read_text()
    object_identity = elf_code_object((output/'mxfp4.o').read_bytes()[:64])
    if object_identity['arch'] != 'gfx900' or object_identity['osabi'] != 64 or object_identity['elf_type'] != 1:
        raise LabError('experiment object is not a native gfx900 HSA relocatable')
    metrics = {name: assembly_metrics(assembly, 'mxfp4_' + name) for name in ('table', 'signed_magnitude')}
    if any(row['scratch_bytes_per_workitem'] or row['forbidden_matrix_instructions'] for row in metrics.values()):
        raise LabError('unexpected scratch or matrix instructions in gfx900 unpack experiment')
    result = {
        'schema': 1, 'status': 'PASS', 'scope': 'INDEPENDENT_INTEGER_UNPACK_COMPILE_AND_CPU_EQUIVALENCE',
        'compiler': dict(identity(compiler), version=run([compiler, '--version']).strip()),
        'host_compiler': dict(identity(host_compiler), version=run([host_compiler, '--version']).splitlines()[0]),
        'commands': [[str(x) for x in command] for command in commands],
        'source_files': [identity(ROOT/'kernels'/name) for name in ('mxfp4_unpack.h', 'mxfp4_unpack.cl', 'mxfp4_unpack_verify.cpp')],
        'artifacts': [identity(output/name) for name in ('mxfp4.s', 'mxfp4.o', 'verify')],
        'metrics': metrics, 'cpu_equivalence': cpu,
        'object_identity': object_identity,
        'hardware_execution': 'NOT_RUN', 'gpu_speedup': None, 'integrated_llama_kernel': False,
        'limitations': ['ISA sizes and instruction counts are static compiler results, not timing.',
                        'CPU oracle exhausts all four-lane nibble patterns; it emulates only used perm selectors 0..7.',
                        'This primitive does not cover E8M0 scaling, dot-product accumulation, alignment, dispatch, or complete model inference.',
                        'The experiment compiler is a separate pinned modern AMD clang, not either container compiler.'],
    }
    (output/'receipt.json').write_text(json.dumps(result, indent=2)+'\n')
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    source = commands.add_parser('source')
    source.add_argument('--community', required=True, type=Path)
    source.add_argument('--sources', required=True, type=Path)
    experiment = commands.add_parser('kernel')
    experiment.add_argument('--compiler', required=True, type=Path)
    experiment.add_argument('--host-compiler', required=True, type=Path)
    experiment.add_argument('--output', required=True, type=Path)
    compare = commands.add_parser('compare-libraries')
    compare.add_argument('--older', required=True, type=Path)
    compare.add_argument('--newer', required=True, type=Path)
    args = parser.parse_args()
    try:
        if args.command == 'source':
            result = source_audit(args.community, args.sources)
        elif args.command == 'kernel':
            result = kernel_experiment(args.compiler, args.host_compiler, args.output)
        else:
            result = compare_libraries(args.older, args.newer)
        print(json.dumps(result, indent=2))
    except (LabError, OSError, ValueError, KeyError, subprocess.TimeoutExpired) as exc:
        parser.exit(1, f'audit failed: {exc}\n')


if __name__ == '__main__':
    main()
