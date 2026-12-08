"""Relocate pinned native gfx900 llama artifacts into a private user deployment.

Only copied llama ELF search strings are changed. Original AMD runtime files stay
byte-identical and outside Git. Startup is separate from GPU qualification.
"""
import argparse
import base64
import csv
import gzip
import json
import os
from pathlib import Path
import re
import shutil
import stat
import struct
import subprocess
import tarfile
import tempfile

from inference.hip_package import EXECUTABLES, MANIFEST, NAMES, ROOT, verify as verify_archive
from rocm.hip_devel import SHA256 as DEVEL_SHA256
from rocm.inventory import linked_library, inspect_kpack, paired_code_objects, elf_code_object
from collections import Counter
from rocm.lab import LabError, ensure_outside_repo, hash_file
from rocm.resources import GIB, memory_available
from sdk.bundle import add

VERSION = '10.1.0a20260823'
ARCHIVE_SHA256 = 'c43d177bec0e5913d356dd231d2297a77c3b45f3a26403b732ef1ee1e933aebd'
SEARCH_PATH = '$ORIGIN'
RUNTIME_DIRS = ('_rocm_sdk_core', '_rocm_sdk_libraries')
PACKAGES = ('rocm-sdk-core', 'rocm-sdk-libraries', 'rocm-sdk-device-gfx900')
DEPLOYMENT_MANIFEST = 'HIP-DEPLOYMENT.json'
COMPILER_COMMIT = '0bace1908348b840e6aa1b4b6e12151dae208158'
COMPILER_NOTICES = {
    'LLVM-LICENSE.TXT': ('llvm/LICENSE.TXT', '8d85c1057d742e597985c7d4e6320b015a9139385cff4cbae06ffc0ebe89afee'),
    'AMD-device-libs-LICENSE.TXT': ('amd/device-libs/LICENSE.TXT', 'a4e8e3ba6e9255928a29d3085f929de402e61413cb0c49276e16b558effa8a2a'),
}
SYSTEM_LIBRARIES = {'libc.so.6', 'libm.so.6', 'libpthread.so.0', 'librt.so.1', 'libdl.so.2',
                    'libstdc++.so.6', 'libgcc_s.so.1', 'libgomp.so.1', 'libssl.so.3', 'libcrypto.so.3',
                    'ld-linux-x86-64.so.2'}


def external(path):
    path = Path(path).absolute()
    if any(p.is_symlink() for p in (path, *path.parents)):
        raise LabError('deployment paths must not traverse symlinks')
    return ensure_outside_repo(path)


def elf_search_strings(path):
    """Return bounded ELF64 dynamic string spans without loading the ELF."""
    with Path(path).open('rb') as stream:
        size = os.fstat(stream.fileno()).st_size
        header = stream.read(64)
        if not 64 <= size <= GIB or header[:7] != b'\x7fELF\x02\x01\x01':
            raise LabError('bounded little-endian ELF64 required')
        offset, = struct.unpack_from('<Q', header, 40)
        width, count, = struct.unpack_from('<HH', header, 58)
        if width != 64 or not 0 < count <= 16384 or offset + count * width > size:
            raise LabError('invalid ELF section table')
        stream.seek(offset)
        sections = [struct.unpack('<IIQQQQIIQQ', stream.read(64)) for _ in range(count)]
        for section in sections:
            if section[1] != 8 and section[4] + section[5] > size:
                raise LabError('ELF section exceeds file')
        dynamics = [s for s in sections if s[1] == 6]
        if len(dynamics) != 1:
            raise LabError('one ELF dynamic section required')
        dynamic = dynamics[0]
        if dynamic[9] != 16 or dynamic[5] % 16 or dynamic[5] > 1024**2 or not 0 < dynamic[6] < count:
            raise LabError('unsupported ELF dynamic section')
        strings = sections[dynamic[6]]
        if strings[1] != 3 or strings[5] > 16 * 1024**2:
            raise LabError('bounded dynamic string table required')
        stream.seek(strings[4]); raw = stream.read(strings[5])
        stream.seek(dynamic[4]); entries = [struct.unpack('<QQ', stream.read(16)) for _ in range(dynamic[5] // 16)]
        def text_at(at):
            end = raw.find(b'\0', at)
            if not 0 <= at < len(raw) or end < 0:
                raise LabError('unterminated ELF dynamic string')
            try:
                return raw[at:end].decode('ascii')
            except UnicodeDecodeError as exc:
                raise LabError('non-ASCII ELF search string') from exc
        paths = [{'tag': tag, 'offset': strings[4] + value, 'string_index': value,
                  'value': text_at(value)} for tag, value in entries if tag in (15, 29)]
        # Refuse to overwrite strings shared with NEEDED/SONAME/symbol names.
        protected = [v for t, v in entries if t in (1, 14, 0x6ffffefb, 0x6ffffefc, 0x7ffffffd, 0x7fffffff)]
        for section in sections:
            if section[1] == 11 and section[6] == dynamic[6]:
                if section[9] != 24 or section[5] % 24 or section[5] > 64 * 1024**2:
                    raise LabError('unsupported ELF dynamic symbols')
                stream.seek(section[4])
                for _ in range(section[5] // 24):
                    protected.append(struct.unpack_from('<I', stream.read(24))[0])
        # GNU version definitions/requirements also carry .dynstr offsets.
        for section in sections:
            if section[1] not in (0x6ffffffe, 0x6ffffffd) or section[6] != dynamic[6]:
                continue
            if section[5] > 16 * 1024**2:
                raise LabError('unbounded ELF version table')
            stream.seek(section[4]); version_data = stream.read(section[5])
            at = 0; seen = set()
            while True:
                if at in seen or len(seen) >= 16384:
                    raise LabError('cyclic or unbounded ELF version table')
                seen.add(at)
                required = section[1] == 0x6ffffffe
                width = 16 if required else 20
                if at % 4 or at + width > len(version_data):
                    raise LabError('truncated ELF version record')
                if required:
                    version, count, file_index, auxiliary, next_record = struct.unpack_from('<HHIII', version_data, at)
                    protected.append(file_index)
                else:
                    version, _, _, count, _, auxiliary, next_record = struct.unpack_from('<HHHHIII', version_data, at)
                if version != 1 or not 0 < count <= 16384 or auxiliary < width:
                    raise LabError('unsupported ELF version record')
                aux_at = at + auxiliary; aux_seen = set()
                for index in range(count):
                    aux_width = 16 if required else 8
                    if aux_at in aux_seen or aux_at % 4 or aux_at + aux_width > len(version_data):
                        raise LabError('truncated or cyclic ELF version auxiliary record')
                    aux_seen.add(aux_at)
                    if required:
                        _, _, _, name_index, next_aux = struct.unpack_from('<IHHII', version_data, aux_at)
                    else:
                        name_index, next_aux = struct.unpack_from('<II', version_data, aux_at)
                    protected.append(name_index)
                    if index + 1 < count and next_aux < aux_width or index + 1 == count and next_aux != 0:
                        raise LabError('invalid ELF version auxiliary chain')
                    aux_at += next_aux
                if next_record == 0:
                    break
                if next_record < width:
                    raise LabError('invalid ELF version record chain')
                at += next_record
        protected_spans = []
        for value in protected:
            # Dynamic strings can share suffixes, so compare the complete
            # protected span including its NUL, not only its first byte.
            text_at(value)
            protected_spans.append((value, raw.find(b'\0', value)))
        for i, row in enumerate(paths):
            begin = row['string_index']; end = begin + len(row['value'])
            if any(begin <= stop and start <= end for start, stop in protected_spans):
                raise LabError('ELF search string overlaps another dynamic string')
            for other in paths[:i]:
                start = other['string_index']; stop = start + len(other['value'])
                if start != begin and begin <= stop and start <= end:
                    raise LabError('ELF search strings overlap each other')
        return paths


def relocate_elf(path, replacement=SEARCH_PATH):
    """Shorten existing search strings in an owned copy; preserve file extents."""
    path = external(path)
    before = path.stat()
    if not stat.S_ISREG(before.st_mode) or before.st_uid != os.geteuid() or before.st_nlink != 1:
        raise LabError('relocation requires an owned unlinked regular copy')
    parts = replacement.split(':')
    if not parts or any(not p or not (p == '$ORIGIN' or p.startswith('$ORIGIN/')) or '..' in p.split('/')[2:] for p in parts):
        raise LabError('only nonempty package-relative ORIGIN search paths permitted')
    encoded = replacement.encode('ascii')
    rows = elf_search_strings(path)
    if not rows:
        return {'original_sha256': hash_file(path), 'sha256': hash_file(path), 'before': [], 'after': [],
                'method': 'no search tag present; unchanged ELF'}
    if any(len(encoded) > len(r['value']) for r in rows):
        raise LabError('replacement exceeds available ELF search string space')
    digest = hash_file(path)
    with path.open('r+b') as stream:
        now = os.fstat(stream.fileno())
        if (before.st_ino, before.st_size, before.st_mtime_ns) != (now.st_ino, now.st_size, now.st_mtime_ns):
            raise LabError('ELF copy changed before relocation')
        for row in rows:
            stream.seek(row['offset'])
            stream.write(encoded + bytes(len(row['value']) + 1 - len(encoded)))
    after = elf_search_strings(path)
    if path.stat().st_size != before.st_size or any(r['value'] != replacement for r in after):
        raise LabError('ELF search string rewrite verification failed')
    return {'original_sha256': digest, 'sha256': hash_file(path),
            'before': [r['value'] for r in rows], 'after': [r['value'] for r in after],
            'method': 'bounded existing .dynstr string rewrite; no relink or GPU code modification'}


def runtime_sources(base):
    """Check matching metadata and installed wheel RECORDs; never import ROCm."""
    base = external(base)
    lock = json.loads((ROOT / 'rocm/therock-torch-eager-lock.json').read_text())
    pinned = {r['name']: r for r in lock['packages'] if r['name'] in PACKAGES}
    records = {}; packages = []
    for name in PACKAGES:
        directory = base / (name.replace('-', '_') + '-' + VERSION + '.dist-info')
        metadata = (directory / 'METADATA').read_text()
        if f'Name: {name}\n' not in metadata or f'Version: {VERSION}\n' not in metadata:
            raise LabError('matching installed runtime distribution metadata required')
        record_path = directory / 'RECORD'
        packages.append({**pinned[name], 'installed_RECORD_sha256': hash_file(record_path)})
        with record_path.open(newline='') as stream:
            for name_in_record, digest, length in csv.reader(stream):
                if name_in_record.split('/')[0] not in RUNTIME_DIRS:
                    continue
                if not digest.startswith('sha256=') or not length.isdecimal():
                    raise LabError('unhashed runtime RECORD entry')
                entry = (digest[7:], int(length))
                if name_in_record in records and records[name_in_record] != entry:
                    raise LabError('ambiguous runtime RECORD entry')
                records[name_in_record] = entry
    selected = {}
    for name in RUNTIME_DIRS:
        for path in sorted((base / name).rglob('*')):
            if '__pycache__' in path.parts or '.devel_links' in path.parts:
                continue
            if path.is_symlink() or not (path.is_file() or path.is_dir()):
                raise LabError('runtime source contains a link or special file')
            if not path.is_file():
                continue
            relative = path.relative_to(base).as_posix()
            expected = records.get(relative)
            if expected is None:
                raise LabError('runtime file absent from pinned distribution RECORD: ' + relative)
            digest = hash_file(path)
            recorded = base64.urlsafe_b64encode(bytes.fromhex(digest)).decode().rstrip('=')
            if (recorded, path.stat().st_size) != expected:
                raise LabError('installed runtime differs from original wheel RECORD: ' + relative)
            selected['runtime/' + relative] = path
    expected_files = {'runtime/' + name for name in records if '__pycache__' not in Path(name).parts and '.devel_links' not in Path(name).parts}
    if not selected or set(selected) != expected_files:
        raise LabError('runtime payload is empty or original RECORD files are missing')
    return selected, packages


def notices(devel, compiler_notices):
    devel = external(devel)
    record = json.loads((devel.parent / 'STAGING.json').read_text())
    if record.get('wheel_sha256') != DEVEL_SHA256 or record.get('development_version') != VERSION:
        raise LabError('notices require the matching pinned original development staging')
    selected = {}
    matching_base = external(record['source_base'])
    allowed_roots = (devel, *(matching_base / n for n in RUNTIME_DIRS))
    for path in sorted((devel / 'share/doc').rglob('*')):
        if path.is_file():
            resolved = path.resolve()
            if not any(resolved.is_relative_to(root) for root in allowed_roots):
                raise LabError('original notice link escapes matching development/runtime trees')
            selected['licenses/ROCm/' + path.relative_to(devel / 'share/doc').as_posix()] = resolved
    llvm = devel / 'lib/llvm/include/llvm/Support/LICENSE.TXT'
    if not llvm.is_file() or llvm.is_symlink():
        raise LabError('original LLVM component license reference required')
    selected['licenses/ROCm/LLVM-Support-LICENSE.TXT'] = llvm
    compiler_notices = external(compiler_notices)
    for name, (_, digest) in COMPILER_NOTICES.items():
        path = compiler_notices / name
        if path.is_symlink() or not path.is_file() or hash_file(path) != digest:
            raise LabError('pinned original LLVM/device-library notice required: ' + name)
        selected['licenses/ROCm/' + name] = path
    required = ('hip/LICENSE.md', 'amd_comgr/LICENSE.txt', 'rocr/LICENSE.md', 'rocblas/LICENSE.md',
                'hipblas/LICENSE.md', 'hipblaslt/LICENSE.md', 'rocsolver/LICENSE.md', 'NOTICES.txt')
    if any('licenses/ROCm/' + n not in selected for n in required):
        raise LabError('required HIP, LLVM/COMGR and BLAS redistribution notices missing')
    return selected


def launcher(name):
    # A clean allowlist makes inherited LD_PRELOAD, LD_AUDIT, ROCM_PATH and
    # architecture overrides unavailable to the executed native process.
    return ('''#!/usr/bin/python3
import os
from pathlib import Path
import sys
root = Path(__file__).resolve().parent
paths = [root / 'bin', root / 'runtime/_rocm_sdk_libraries/lib', root / 'runtime/_rocm_sdk_core/lib',
         root / 'runtime/_rocm_sdk_core/lib/rocm_sysdeps/lib', root / 'runtime/_rocm_sdk_core/lib/host-math/lib',
         root / 'runtime/_rocm_sdk_core/lib/llvm/lib']
env = {'PATH': '/usr/bin:/bin', 'LANG': 'C.UTF-8', 'LD_LIBRARY_PATH': ':'.join(map(str, paths))}
os.execve(root / 'bin/''' + name + "', [str(root / 'bin/" + name + "'), *sys.argv[1:]], env)\n").encode()


def file_rows(root):
    rows = []
    for path in sorted(root.rglob('*')):
        if path.is_symlink():
            raise LabError('deployment must not contain symlinks')
        if not (path.is_file() or path.is_dir()):
            raise LabError('deployment must not contain special files')
        if path.is_file() and path != root / DEPLOYMENT_MANIFEST:
            rows.append({'path': path.relative_to(root).as_posix(), 'bytes': path.stat().st_size,
                         'mode': stat.S_IMODE(path.stat().st_mode), 'sha256': hash_file(path)})
    return rows


def stage(archive, base, devel, destination, compiler_notices):
    archive = external(archive); destination = external(destination)
    if destination.exists() or not destination.parent.is_dir():
        raise LabError('new deployment directory in an existing external parent required')
    if hash_file(archive) != ARCHIVE_SHA256:
        raise LabError('Phase9 native HIP input archive differs from reviewed digest')
    artifact = verify_archive(archive)
    expected_commit = json.loads((ROOT / 'inference/model-lock.json').read_text())['llama_commit']
    if artifact.get('source_commit') != expected_commit or {r['path'] for r in artifact['files'] if r['path'].startswith('bin/')} != {'bin/' + n for n in NAMES}:
        raise LabError('pinned native llama archive inventory required')
    runtime, packages = runtime_sources(base)
    notice_files = notices(devel, compiler_notices)
    required = sum(p.stat().st_size for p in runtime.values()) + sum(r['bytes'] for r in artifact['files']) + 16 * 1024**2
    available = memory_available()
    if shutil.disk_usage(destination.parent).free < required + GIB or available is None or available < 512 * 1024**2 + GIB:
        raise LabError('deployment disk/memory reserve insufficient')
    destination.mkdir(mode=0o700)
    with tarfile.open(archive, 'r:gz') as source:
        for row in artifact['files']:
            path = destination / row['path']; path.parent.mkdir(parents=True, exist_ok=True)
            with source.extractfile(row['path']) as src, path.open('xb') as out:
                shutil.copyfileobj(src, out, 1024**2)
            path.chmod(row['mode'])
    changes = {}
    for name in sorted(NAMES):
        changes['bin/' + name] = relocate_elf(destination / 'bin' / name)
    for relative, source in {**runtime, **notice_files}.items():
        path = destination / relative; path.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, path)
        path.chmod(0o755 if os.access(source, os.X_OK) else 0o644)
    for name in sorted(EXECUTABLES):
        path = destination / name; path.write_bytes(launcher(name)); path.chmod(0o755)
    audit = linked_library(destination / 'bin/libggml-hip.so.1')
    if not audit['all_native_gfx900'] or {r['abi_version'] for r in audit['code_objects']} != {4}:
        raise LabError('native gfx900 ABI4 linked code-object coverage differs')
    result = {'schema': 1, 'status': 'STAGED', 'scope': 'PRIVATE_NATIVE_HIP_USER_DEPLOYMENT',
              'input_archive_sha256': ARCHIVE_SHA256, 'source_commit': expected_commit,
              'runtime_version': VERSION, 'runtime_packages': packages,
              'source_development_wheel_sha256': DEVEL_SHA256, 'relocations': changes,
              'compiler_notice_sources': [{'path': name, 'url': 'https://raw.githubusercontent.com/ROCm/llvm-project/' + COMPILER_COMMIT + '/' + member, 'sha256': digest}
                                          for name, (member, digest) in COMPILER_NOTICES.items()],
              'native_linked_objects': len(audit['code_objects']), 'native_architecture': 'gfx900',
              'code_object_abis': [4], 'files': file_rows(destination),
              'host_installation': False, 'base_modified': False, 'runtime_redistribution_authorized': False,
              'hardware_execution': 'NOT_RUN', 'production_qualified': False,
              'limitations': ['Runtime installed RECORDs checked; original wheel acquisition digests remain pinned in the lock.',
                             'Private deployment includes separately acquired runtime; no public runtime redistribution.',
                             'No GPU correctness, dependent kernel dispatch coverage, inference or performance qualification.']}
    (destination / DEPLOYMENT_MANIFEST).write_text(json.dumps(result, indent=2) + '\n')
    return result


def verify_deployment(destination):
    destination = external(destination)
    manifest = destination / DEPLOYMENT_MANIFEST
    if manifest.is_symlink():
        raise LabError('deployment manifest must be a regular file')
    record = json.loads(manifest.read_text())
    entries = record.get('files') if isinstance(record, dict) else None
    if not isinstance(entries, list) or any(not isinstance(r, dict) or set(r) != {'path', 'bytes', 'mode', 'sha256'}
            or not isinstance(r['path'], str) or type(r['bytes']) is not int or type(r['mode']) is not int
            or not isinstance(r['sha256'], str) or not re.fullmatch('[0-9a-f]{64}', r['sha256']) for r in entries):
        raise LabError('invalid deployment file records')
    if (type(record.get('schema')) is not int or record.get('schema') != 1 or record.get('hardware_execution') != 'NOT_RUN'
            or record.get('production_qualified') is not False or record.get('files') != file_rows(destination)):
        raise LabError('deployment content differs from unqualified manifest')
    for name in NAMES:
        expected = [] if name == 'libggml-base.so.1' else [SEARCH_PATH]
        if [r['value'] for r in elf_search_strings(destination / 'bin' / name)] != expected:
            raise LabError('deployment has unexpected ELF search paths')
    return record


def clean_environment(destination, *, no_devices=False):
    paths = [destination / 'bin', destination / 'runtime/_rocm_sdk_libraries/lib',
             destination / 'runtime/_rocm_sdk_core/lib', destination / 'runtime/_rocm_sdk_core/lib/rocm_sysdeps/lib',
             destination / 'runtime/_rocm_sdk_core/lib/host-math/lib', destination / 'runtime/_rocm_sdk_core/lib/llvm/lib']
    result = {'PATH': '/usr/bin:/bin', 'LANG': 'C.UTF-8', 'LD_LIBRARY_PATH': ':'.join(map(str, paths)),
              'LD_BIND_NOW': '1'}
    if no_devices:
        result.update(HIP_VISIBLE_DEVICES='', ROCR_VISIBLE_DEVICES='')
    return result


def loader_dependencies(text, required=None):
    """Parse every resolved loader edge, including deployment paths with spaces."""
    rows = []
    for line in text.splitlines():
        if '=>' not in line:
            continue
        found = re.fullmatch(r'\s*(\S+)\s+=>\s+(.+?)\s+\(0x[0-9a-fA-F]+\)\s*', line)
        if not found:
            raise LabError('unrecognized or unresolved loader dependency line')
        rows.append(found.groups())
    if required is None:required = {'libggml-hip.so.1', 'libhipblas.so.3', 'librocblas.so.5', 'libamdhip64.so.7'}
    if not required.issubset({name for name, _ in rows}):
        raise LabError('loader receipt lacks required HIP application/runtime edges')
    return rows


def unprivileged_devices():
    nodes = (Path('/dev/kfd'), *sorted(Path('/dev/dri').glob('renderD*')), *sorted(Path('/dev/dri').glob('card*')))
    devices = [{'path': str(p), 'exists': p.exists(), 'read_access': os.access(p, os.R_OK),
                'write_access': os.access(p, os.W_OK)} for p in nodes]
    if os.geteuid() == 0 or any(r['read_access'] or r['write_access'] for r in devices):
        raise LabError('no-GPU startup requires unprivileged caller without GPU node read/write access')
    if any(os.access(p, os.R_OK | os.W_OK) for p in Path('/sys/bus/pci/devices').glob('*/resource[0-9]*')):
        raise LabError('no-GPU startup refuses writable PCI BAR access')
    return devices


def startup(destination):
    """Strict no-GPU version startup; fail if the caller can access GPU nodes.

    CLI/server --version exits from common argument parsing before backend init.
    llama-bench initializes backends first and therefore is loader-audited only.
    """
    destination = external(destination)
    record = verify_deployment(destination)
    devices = unprivileged_devices()
    loader = Path('/lib64/ld-linux-x86-64.so.2').resolve()
    env = clean_environment(destination, no_devices=True)
    reports = []
    for name in sorted(EXECUTABLES):
        command = [str(loader), '--list', str(destination / 'bin' / name)]
        reply = subprocess.run(command, env=env, cwd='/', capture_output=True, text=True, timeout=30)
        resolved = loader_dependencies(reply.stdout)
        if reply.returncode or not resolved or 'not found' in reply.stdout + reply.stderr:
            raise LabError('isolated loader dependency resolution failed: ' + name + ': ' + reply.stderr)
        dependencies = []
        for library, selected in resolved:
            path = Path(selected).resolve()
            private = path.is_relative_to(destination)
            if not private and (Path(library).name not in SYSTEM_LIBRARIES or not path.is_relative_to('/usr/lib')):
                raise LabError('loader selected unapproved external dependency: ' + selected)
            dependencies.append({'library': library, 'path': str(path.relative_to(destination)) if private else str(path),
                                 'scope': 'PRIVATE_RUNTIME' if private else 'SYSTEM_ABI', 'sha256': hash_file(path)})
        item = {'binary': name, 'loader_command': command, 'loader_status': 'PASS',
                'dependencies': dependencies, 'loader_stdout': reply.stdout}
        if name == 'llama-bench':
            item.update(startup_status='NOT_RUN', reason='Pinned upstream calls ggml_backend_load_all before parsing --version; only loader validation authorized without GPU initialization.')
        else:
            command = [str(destination / 'bin' / name), '--version']
            reply = subprocess.run(command, env=env, cwd='/', capture_output=True, text=True, timeout=30)
            if reply.returncode or '7d58ebd' not in reply.stdout + reply.stderr:
                raise LabError('no-GPU version startup failed: ' + name + ': ' + reply.stderr)
            item.update(startup_status='PASS', command=command, returncode=reply.returncode,
                        stdout=reply.stdout, stderr=reply.stderr, eager_symbol_binding=True)
            command = [str(destination / name), '--version']
            launched = subprocess.run(command, env=env, cwd='/', capture_output=True, text=True, timeout=30)
            if launched.returncode or '7d58ebd' not in launched.stdout + launched.stderr:
                raise LabError('relocated launcher version startup failed: ' + name + ': ' + launched.stderr)
            item.update(launcher_status='PASS', launcher_command=command, launcher_returncode=launched.returncode,
                        launcher_stdout=launched.stdout, launcher_stderr=launched.stderr)
        reports.append(item)
    return {'schema': 1, 'status': 'PASS', 'scope': 'NO_GPU_LOADER_AND_VERSION_STARTUP',
            'deployment': str(destination), 'manifest_sha256': hash_file(destination / DEPLOYMENT_MANIFEST),
            'source_commit': record['source_commit'], 'effective_uid': os.geteuid(), 'effective_gid': os.getegid(),
            'supplementary_groups': os.getgroups(), 'devices': devices, 'environment': env, 'binaries': reports,
            'gpu_execution': 'NOT_RUN', 'gpu_correctness': 'NOT_RUN', 'gpu_benchmark': 'NOT_RUN',
            'production_qualified': False, 'host_driver_changes': False,
            'limitations': ['CLI/server --version exits before backend initialization; BLAS/runtime loaded and symbols eagerly bound, but kernels never dispatched.',
                           'No environment device masking is claimed as an OS security boundary; existing node permissions prevent GPU access.',
                           'llama-bench startup remains NOT_RUN because backend initialization precedes version parsing.']}


def fresh_startup(archive, digest, runtime, destination):
    """Fresh application extraction using an explicitly bound existing runtime."""
    archive = external(archive); runtime = external(runtime); destination = external(destination)
    if not re.fullmatch('[0-9a-f]{64}', digest) or hash_file(archive) != digest:
        raise LabError('fresh extraction requires the exact reviewed application archive digest')
    source = verify_archive(archive)
    matching = verify_deployment(runtime.parent)
    if runtime.name != 'runtime' or source.get('source_commit') != matching.get('source_commit') or source.get('runtime_included') is not False:
        raise LabError('fresh application and separately staged runtime must match')
    devices = unprivileged_devices()
    if destination.exists() or not destination.parent.is_dir() or shutil.disk_usage(destination.parent).free < sum(r['bytes'] for r in source['files']) + GIB:
        raise LabError('fresh extraction requires a new directory and 1GiB reserve')
    destination.mkdir(mode=0o700)
    with tarfile.open(archive, 'r:gz') as package:
        for row in source['files']:
            path = destination / row['path']; path.parent.mkdir(parents=True, exist_ok=True)
            with package.extractfile(row['path']) as stream, path.open('xb') as out:
                shutil.copyfileobj(stream, out, 1024**2)
            path.chmod(row['mode'])
            if hash_file(path) != row['sha256']:
                raise LabError('fresh application extraction hash differs')
    (destination / 'runtime').symlink_to(runtime, target_is_directory=True)
    env = clean_environment(destination, no_devices=True); results = []
    loader = str(Path('/lib64/ld-linux-x86-64.so.2').resolve())
    for name in sorted(EXECUTABLES):
        command = [loader, '--list', str(destination / 'bin' / name)]
        reply = subprocess.run(command, env=env, cwd='/', capture_output=True, text=True, timeout=30)
        if reply.returncode:
            raise LabError('fresh extraction loader resolution failed: ' + reply.stderr)
        dependencies = []
        for library, selected in loader_dependencies(reply.stdout):
            path = Path(selected).resolve()
            private = path.is_relative_to(destination) or path.is_relative_to(runtime)
            if not private and (Path(library).name not in SYSTEM_LIBRARIES or not path.is_relative_to('/usr/lib')):
                raise LabError('fresh loader selected an unapproved dependency: ' + selected)
            dependencies.append({'library': library, 'path': str(path), 'sha256': hash_file(path),
                                 'scope': 'FRESH_APPLICATION_OR_EXPLICIT_RUNTIME' if private else 'SYSTEM_ABI'})
        item = {'binary': name, 'loader_status': 'PASS', 'loader_command': command, 'dependencies': dependencies}
        if name == 'llama-bench':
            item.update(startup_status='NOT_RUN', reason='Upstream backend initialization precedes version parsing.')
        else:
            for label, executable in [('native', destination / 'bin' / name), ('launcher', destination / name)]:
                command = [str(executable), '--version']
                reply = subprocess.run(command, env=env, cwd='/', capture_output=True, text=True, timeout=30)
                if reply.returncode or '7d58ebd' not in reply.stdout + reply.stderr:
                    raise LabError('fresh application version startup failed: ' + name + ': ' + reply.stderr)
                item[label] = {'status': 'PASS', 'command': command, 'returncode': reply.returncode,
                               'stdout': reply.stdout, 'stderr': reply.stderr}
            item['startup_status'] = 'PASS'
        results.append(item)
    return {'schema': 1, 'status': 'PASS', 'scope': 'FRESH_APPLICATION_ARCHIVE_EXTRACTION_WITH_EXPLICIT_MATCHING_RUNTIME',
            'archive': str(archive), 'archive_sha256': digest, 'destination': str(destination),
            'runtime_reused': str(runtime), 'runtime_manifest_sha256': hash_file(runtime.parent / DEPLOYMENT_MANIFEST),
            'runtime_copied': False, 'runtime_symlink_is_explicit_external_dependency': True,
            'real_uid': os.getuid(), 'effective_uid': os.geteuid(), 'real_gid': os.getgid(), 'effective_gid': os.getegid(),
            'supplementary_groups': os.getgroups(), 'devices': devices, 'environment': env, 'binaries': results,
            'gpu_execution': 'NOT_RUN', 'production_qualified': False,
            'limitations': ['Fresh application extraction reuses separately staged matching runtime to preserve disk reserve.',
                           'This does not simulate a pristine Noble VM or prove stock Noble ROCm ABI compatibility.',
                           'Bench startup and every GPU workload remain NOT_RUN.']}


def audit_runtime(destination):
    """Inventory explicit runtime images, retaining mixed/legacy targets honestly."""
    destination = external(destination)
    manifest = verify_deployment(destination)
    files = []; objects = []
    for row in manifest['files']:
        relative = row['path']; path = destination / relative
        if not relative.startswith('runtime/') or path.suffix not in ('.kpack', '.hsaco', '.co', '.amdgpu'):
            continue
        if path.suffix == '.kpack':
            with path.open('rb') as stream:
                images = inspect_kpack(stream, row['bytes'])
        else:
            with path.open('rb') as stream:
                header = stream.read(64)
            if header.startswith(b'CCOB'):
                if row['bytes'] > 32 * 1024**2:
                    raise LabError('unbounded compressed runtime offload bundle')
                images = paired_code_objects(path.read_bytes())
            else:
                images = [elf_code_object(header)]
        files.append({'path': relative, 'bytes': row['bytes'], 'sha256': row['sha256'], 'objects': len(images),
                      'architectures': dict(Counter(r['arch'] for r in images)),
                      'abis': dict(Counter(str(r['abi_version']) for r in images))})
        objects.extend({'path': relative, **image} for image in images)
    blas = [r for r in objects if r['path'].endswith('/blas_lib_gfx900.kpack')]
    if not blas or not all(r['native_gfx900_hsa'] and r['abi_version'] == 4 for r in blas):
        raise LabError('matching BLAS KPAK requires exclusively native gfx900 ABI4 images')
    return {'schema': 1, 'status': 'PASS', 'scope': 'ALL_EXPLICIT_STAGED_RUNTIME_KPACK_AND_LOOSE_DEVICE_FILES',
            'manifest_sha256': hash_file(destination / DEPLOYMENT_MANIFEST), 'files': files, 'code_objects': objects,
            'architectures': dict(Counter(r['arch'] for r in objects)),
            'abis': dict(Counter(str(r['abi_version']) for r in objects)),
            'gfx900_abis': dict(Counter(str(r['abi_version']) for r in objects if r['native_gfx900_hsa'])),
            'blas_kpack_images': len(blas), 'blas_all_native_gfx900_abi4': True,
            'all_native_gfx900': all(r['native_gfx900_hsa'] for r in objects), 'gpu_execution': 'NOT_RUN',
            'limitations': ['Full SDK contains multiarch and legacy code objects; not every runtime image targets gfx900.',
                           'Host ELF inline runtime offload sections are outside this explicit-file pass.',
                           'Static headers do not establish dispatcher coverage, ABI execution compatibility or numerical correctness.']}


def export_artifacts(destination, output):
    """Export relocated MIT application plus notices/launchers, excluding runtime."""
    destination = external(destination); output = external(output)
    deployment = verify_deployment(destination)
    selected = [r for r in deployment['files'] if not r['path'].startswith('runtime/')]
    if output.exists() or shutil.disk_usage(output.parent).free < 512 * 1024**2 + GIB:
        raise LabError('new artifact output and destination reserve required')
    with tempfile.TemporaryDirectory(dir=output.parent) as temporary:
        candidate = Path(temporary) / 'hip.tar.gz'
        with candidate.open('xb') as out, gzip.GzipFile(filename='', mode='wb', fileobj=out, mtime=0) as gz, tarfile.open(fileobj=gz, mode='w|') as archive:
            for row in selected:
                with (destination / row['path']).open('rb') as stream:
                    member = tarfile.TarInfo(row['path']); member.size = row['bytes']; member.mode = row['mode']
                    archive.addfile(member, stream)
            manifest = {'schema': 1, 'scope': 'RELOCATED_NATIVE_HIP_APPLICATION_AND_NOTICES',
                        'source_commit': deployment['source_commit'], 'files': selected,
                        'hardware_execution': 'NOT_RUN', 'production_qualified': False, 'runtime_included': False,
                        'linked_gfx900_objects': deployment['native_linked_objects'],
                        'runtime_requirement': 'Separately acquire matching TheRock ' + VERSION + '; stage runtime/_rocm_sdk_core and runtime/_rocm_sdk_libraries beside bin.',
                        'licensing': 'Pinned llama.cpp MIT build plus original upstream and AMD HIP/BLAS/LLVM notices. No AMD runtime, firmware or driver binaries included.',
                        'limitations': ['Requires a separate deployment-bound loader/version startup receipt; target system ABI requires validation.',
                                        'GPU execution and numerical qualification remain NOT_RUN.']}
            add(archive, MANIFEST, (json.dumps(manifest, indent=2) + '\n').encode(), 0o644)
        verify_archive(candidate); os.link(candidate, output)
    return {'status': 'PASS', 'path': str(output), 'bytes': output.stat().st_size, 'sha256': hash_file(output),
            'runtime_included': False, 'hardware_execution': 'NOT_RUN', 'production_qualified': False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='action', required=True)
    p = commands.add_parser('stage'); p.add_argument('--archive', required=True, type=Path)
    p.add_argument('--base', required=True, type=Path); p.add_argument('--devel', required=True, type=Path)
    p.add_argument('--destination', required=True, type=Path); p.add_argument('--compiler-notices', required=True, type=Path)
    for name in ('verify', 'startup', 'runtime-audit'):
        p = commands.add_parser(name); p.add_argument('destination', type=Path)
    p = commands.add_parser('fresh-startup'); p.add_argument('--archive', required=True, type=Path)
    p.add_argument('--sha256', required=True); p.add_argument('--runtime', required=True, type=Path)
    p.add_argument('--destination', required=True, type=Path)
    p = commands.add_parser('export'); p.add_argument('destination', type=Path); p.add_argument('output', type=Path)
    args = parser.parse_args()
    try:
        if args.action == 'stage': result = stage(args.archive, args.base, args.devel, args.destination, args.compiler_notices)
        elif args.action == 'verify': result = verify_deployment(args.destination)
        elif args.action == 'startup': result = startup(args.destination)
        elif args.action == 'runtime-audit': result = audit_runtime(args.destination)
        elif args.action == 'fresh-startup': result = fresh_startup(args.archive, args.sha256, args.runtime, args.destination)
        else: result = export_artifacts(args.destination, args.output)
        print(json.dumps(result, indent=2))
    except (OSError, ValueError, KeyError, TypeError, LabError, tarfile.TarError, subprocess.SubprocessError) as exc:
        parser.exit(2, f'HIP deployment: {exc}\n')


if __name__ == '__main__':
    main()
