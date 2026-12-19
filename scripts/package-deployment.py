#!/usr/bin/env python3
"""Build verified commissioning ZIPs from compiled local and Windows CI inputs."""
import argparse
from hashlib import sha256
import io
import json
from pathlib import Path
import shutil
import stat
import struct
import subprocess
import sys
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from inference.hip_deployment import elf_search_strings, relocate_elf
from rocm.community import record
from rocm.inventory import linked_library
from vegarevive.__main__ import digest

LLAMA = 'c08d28d08871715fd68accffaeeb76ddcaede658'
COMPONENTS = {
    'Linux-Driver': ('driver',),
    'ROCm-gfx900': ('rocm',),
    'Vulkan-Compute': ('vulkan',),
    'Firmware-Tools': ('firmware',),
    'Diagnostics': ('diagnostics', 'rocm'),
    'AI-Runtime': ('rocm', 'vulkan'),
    'Full-Deployment': ('driver', 'rocm', 'vulkan', 'firmware', 'diagnostics'),
}
ACTIONS = ('uninstall', 'diagnose', 'collect-logs', 'verify-rocm', 'verify-vulkan',
           'benchmark-single', 'benchmark-multi', 'stress-test')


def git(directory, *args):
    return subprocess.check_output(['git', '-C', str(directory), *args], text=True).strip()


def wrapper(action, source, options=''):
    return (f'#!/usr/bin/env bash\nset -euo pipefail\n'
            'here="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)"\n'
            'export PYTHONDONTWRITEBYTECODE=1\n'
            f'export PYTHONPATH="$here/{source}"\n'
            f'exec /usr/bin/python3 -m sdk.deploy {action}{options} "$@"\n').encode()


def zip_entry(zipper, filename, item, executable=False):
    info = zipfile.ZipInfo(filename, (2026, 1, 1, 0, 0, 0))
    mode = 0o700 if executable else 0o600
    info.create_system = 3
    info.external_attr = (stat.S_IFREG | mode) << 16
    info.compress_type = zipfile.ZIP_DEFLATED
    stream = item.open('rb') if isinstance(item, Path) else io.BytesIO(item)
    with stream, zipper.open(info, 'w') as writer:
        shutil.copyfileobj(stream, writer, 1024**2)


def archive(destination, entries):
    with zipfile.ZipFile(destination, 'x', compression=zipfile.ZIP_DEFLATED) as zipper:
        for name, (item, executable) in sorted(entries.items()):
            zip_entry(zipper, name, item, executable)
    with zipfile.ZipFile(destination) as zipper:
        if zipper.testzip() is not None or sorted(zipper.namelist()) != sorted(entries):
            raise ValueError('archive integrity or member set mismatch: ' + destination.name)


def file_entries(path):
    return {file.relative_to(path).as_posix(): (file, bool(file.stat().st_mode & 0o111))
            for file in path.rglob('*') if file.is_file() and not file.is_symlink()}


def windows_entries(directory, windows_run):
    entries = {}
    for name in git(ROOT, 'ls-files', 'drivers/windows', 'windows').splitlines():
        if Path(name).suffix in ('.py', '.ps1', '.json', '.cpp'):
            entries[name] = (ROOT / name, False)
    build = directory / 'vr-windows-compute.exe'
    receipt = json.loads((directory / 'build.json').read_text(encoding='utf-8-sig'))
    source = (ROOT / 'windows/compute/probe.cpp').read_bytes()
    source_digests = {sha256(source).hexdigest(), sha256(source.replace(b'\r\n', b'\n').replace(b'\n', b'\r\n')).hexdigest()}
    if (build.is_symlink() or not build.is_file() or receipt['status'] != 'BUILD_PASS'
            or receipt['architecture'] != 'x64' or digest(build) != receipt['executable_sha256']
            or receipt['source_sha256'] not in source_digests):
        raise ValueError('Windows CI artifact does not match its build and source digests')
    with build.open('rb') as stream:
        header = stream.read(64)
        if len(header) != 64 or header[:2] != b'MZ':
            raise ValueError('expected a Windows PE executable')
        stream.seek(struct.unpack_from('<I', header, 60)[0])
        if stream.read(6) != b'PE\x00\x00\x64\x86':
            raise ValueError('expected native AMD64 Windows machine code')
    entries['compute/vr-windows-compute.exe'] = (build, True)
    receipt.update(executable='vr-windows-compute.exe', github_actions_run=windows_run)
    entries['compute/build.json'] = (json.dumps(receipt, indent=2).encode(), False)
    return entries


def build_mi25_probe(temporary):
    """Compile release inputs independently of any development APU smoke build."""
    probe = temporary / 'vulkan-mi25'
    probe.mkdir()
    subprocess.run(['glslc', '--target-env=vulkan1.1', ROOT / 'kernels/vulkan_probe.comp',
                    '-o', probe / 'probe.spv'], check=True)
    subprocess.run(['c++', '-std=c++17', '-O2', ROOT / 'kernels/vulkan_probe.cpp',
                    '-o', probe / 'probe', '-lvulkan'], check=True)
    subprocess.run([probe / 'probe', '--check-mi25-target'], check=True)
    return probe


def compile_inputs(artifacts, native, temporary):
    llama = artifacts / 'llama-vulkan-c08'
    if git(llama / 'source', 'rev-parse', 'HEAD') != LLAMA or git(llama / 'source', 'status', '--porcelain'):
        raise ValueError('expected an unmodified pinned Vulkan source checkout')
    built = llama / 'build/bin'
    names = ('llama-server', 'llama-bench', 'llama-cli', 'llama-quantize', 'vr-vulkan-devices',
             'libggml.so.0', 'libggml-base.so.0', 'libggml-cpu.so.0', 'libggml-vulkan.so.0',
             'libllama.so.0', 'libmtmd.so.0')
    system = temporary / 'llama-vulkan'
    system.mkdir()
    for name in names:
        target = system / name
        shutil.copyfile((built / name).resolve(strict=True), target)
        paths = elf_search_strings(target)
        if paths and any(row['value'] != '$ORIGIN' for row in paths):
            relocate_elf(target, '$ORIGIN')
        target.chmod(0o700)
    shutil.copyfile(llama / 'source/LICENSE', system / 'LICENSE')
    shutil.copyfile(llama / 'source/licenses/LICENSE-jsonhpp', system / 'LICENSE-jsonhpp')
    common = 'share/vegarevive/'
    vulkan = {common + 'llama-vulkan/' + k: v for k, v in file_entries(system).items()}
    probe = build_mi25_probe(temporary)
    vulkan.update({common + 'vulkan/' + name: (probe / name, name == 'probe') for name in ('probe', 'probe.spv')})
    hip = {
        common + 'collectors/gfx900-smoke': (native / 'gfx900-smoke', True),
        **{common + 'collectors/' + name: (native / 'collectors' / name, name != 'SHA256SUMS')
           for name in ('hip-transfers', 'rccl-probe', 'SHA256SUMS')},
        **{common + 'stability/' + name: (native / 'stability' / name, name == 'gfx900-stability')
           for name in ('gfx900-stability', 'SHA256SUMS', 'SOURCE-SHA256')},
    }
    mx = artifacts / 'gfx900-mxfp4-native'
    expected = (mx / 'SHA256SUMS').read_text().splitlines()[0].split()[0]
    if digest(mx / 'libggml-hip.so') != expected:
        raise ValueError('MXFP4 binary digest differs from the verified ROCm module')
    for name in ('libggml-hip.so', 'BUILD.json', 'SHA256SUMS', 'RELOCATION.json', 'CODE-OBJECTS.json',
                 'baseline-mxfp4-mm1.isa', 'sdwa-mxfp4-mm1.isa'):
        hip[common + 'hip-experimental/' + name] = (mx / name, name == 'libggml-hip.so')
    hip[common + 'hip-experimental/LICENSE'] = (system / 'LICENSE', False)
    for path in (native / 'gfx900-smoke', native / 'stability/gfx900-stability', mx / 'libggml-hip.so'):
        code = linked_library(path)
        if set(code['architectures']) != {'gfx900'}:
            raise ValueError('expected native gfx900 code in ' + str(path))
    return vulkan, hip


def payload_entries(base, vulkan, hip, features):
    files = {**base}
    if 'vulkan' in features:
        files.update(vulkan)
    if 'driver' in features or 'diagnostics' in features:
        files.update({k: v for k, v in vulkan.items() if '/vulkan/' in k})
    if 'rocm' in features:
        files.update(hip)
    if 'firmware' in features:
        files['share/vegarevive/CH341A.md'] = (ROOT / 'firmware/recovery/CH341A.md', False)
    for action in ACTIONS:
        files[action + '.sh'] = (wrapper(action, 'lib/vegarevive'), True)
    files['bin/vegarevive'] = (
        b'#!/usr/bin/env python3\nimport sys\nfrom pathlib import Path\n'
        b'sys.dont_write_bytecode=True\napp=Path(__file__).resolve().parents[1]\n'
        b'sys.path.insert(0,str(app/"lib/vegarevive"))\n'
        b'if not (len(sys.argv)>1 and sys.argv[1].split("=")[0]=="--state-dir"):\n'
        b'    sys.argv[1:1]=["--state-dir",str(app.parent/"state")]\n'
        b'from vegarevive.__main__ import main\nmain()\n', True)
    files.pop('bin/vegarevive-uninstall', None)
    return files


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('artifacts', 'native', 'vram-build', 'windows', 'output'):
        parser.add_argument('--' + name, required=True, type=Path)
    parser.add_argument('--windows-run', required=True, type=int)
    args = parser.parse_args()
    if git(ROOT, 'status', '--porcelain'):
        parser.error('package a clean source commit')
    if args.output.exists() or args.output.is_symlink():
        parser.error('choose a new dist directory')
    revision = git(ROOT, 'rev-parse', 'HEAD')
    with tempfile.TemporaryDirectory(prefix='vega-deployment-') as directory:
        scratch = Path(directory)
        operator = scratch / 'operator'
        subprocess.run([str(ROOT / 'install.sh'), '--operator-prefix', str(operator),
                        '--vram-build', str(args.vram_build)], check=True, stdout=subprocess.DEVNULL)
        base = file_entries(operator)
        for name in ('FIRST_BOOT_RUNBOOK.md', 'RECOVERY.md', 'COMPUTE_COMPATIBILITY.md'):
            base['share/vegarevive/' + name] = (ROOT / 'docs' / name, False)
        vulkan, hip = compile_inputs(args.artifacts, args.native, scratch)
        windows = windows_entries(args.windows, args.windows_run)
        payloads = {}
        for component, features in COMPONENTS.items():
            files = payload_entries(base, vulkan, hip, features)
            metadata = {'schema': 1, 'source_commit': revision, 'component': component, 'features': list(features),
                        'dependencies': {'llama_cpp': LLAMA,
                                         'rocm_image': record('rocm-7.2.1')['immutable_image'],
                                         'hip_llama_image': record('llama-7.2.1')['immutable_image']},
                        'supported_host': 'Ubuntu 24.04 x86_64', 'physical_mi25_validation': 'NOT_RUN',
                        'files': {}}
            for name, (item, executable) in files.items():
                count, hashed = (item.stat().st_size, digest(item)) if isinstance(item, Path) else (
                                len(item), sha256(item).hexdigest())
                metadata['files'][name] = {'bytes': count, 'sha256': hashed, 'mode': 0o700 if executable else 0o600}
            entries = {'payload/' + name: item for name, item in files.items()}
            entries['DEPLOYMENT.json'] = (json.dumps(metadata, indent=2, sort_keys=True).encode(), False)
            entries['install.sh'] = (wrapper('install', 'payload/lib/vegarevive', ' --bundle "$here"'), True)
            for action in ('diagnose', 'collect-logs'):
                entries[action + '.sh'] = (wrapper(action, 'payload/lib/vegarevive'), True)
            entries['uninstall.sh'] = (wrapper('uninstall', 'payload/lib/vegarevive', ' --prefix /srv/vega'), True)
            if component == 'Full-Deployment':
                entries.update({'Windows/' + name: item for name, item in windows.items()})
            payloads[component] = entries
        args.output.mkdir(mode=0o700)
        for component, entries in {**payloads, 'Windows-Driver': windows}.items():
            target = args.output / ('VegaRevive-' + component + '.zip')
            archive(target, entries)
            print(target, target.stat().st_size, flush=True)
        with (args.output / 'SHA256SUMS').open('x') as sums:
            for path in sorted(args.output.glob('*.zip')):
                sums.write(digest(path) + '  ' + path.name + '\n')


if __name__ == '__main__':
    main()
