"""Offline relocation/loader-policy regressions; no GPU initialization."""
from hashlib import sha256
import base64
import csv
import json
import os
from pathlib import Path
import shutil
import struct
import tempfile
import unittest
from unittest.mock import patch

from inference import hip_deployment as hip
from inference.hip_package import verify as verify_archive
from rocm.lab import LabError


def elf(path, *, protected=None, search=None, search_indices=None):
    search = '/original/build/bin::/original/devel/_rocm_sdk_devel/lib:' if search is None else search
    raw_strings = b'\0' + search.encode() + b'\0'
    search_indices = [1] if search_indices is None else search_indices
    entries = [(29, value) for value in search_indices]
    if protected is not None:
        entries.append((1, protected))
    entries.append((0, 0))
    shoff = 64; string_at = 64 + 4 * 64
    dynamic_at = string_at + len(raw_strings)
    dynamic_bytes = b''.join(struct.pack('<QQ', *e) for e in entries)
    symbols_at = dynamic_at + len(dynamic_bytes)
    raw = bytearray(symbols_at + 24); raw[:7] = b'\x7fELF\x02\x01\x01'
    struct.pack_into('<Q', raw, 40, shoff); struct.pack_into('<HHH', raw, 58, 64, 4, 0)
    struct.pack_into('<IIQQQQIIQQ', raw, shoff + 64, 0, 3, 0, 0, string_at, len(raw_strings), 0, 0, 1, 0)
    struct.pack_into('<IIQQQQIIQQ', raw, shoff + 128, 0, 6, 0, 0, dynamic_at, len(dynamic_bytes), 1, 0, 8, 16)
    struct.pack_into('<IIQQQQIIQQ', raw, shoff + 192, 0, 11, 0, 0, symbols_at, 24, 1, 0, 8, 24)
    raw[string_at:dynamic_at] = raw_strings; raw[dynamic_at:symbols_at] = dynamic_bytes
    path.write_bytes(raw)
    return bytes(raw)


def version_table(path, *, definition=False, name_index=0):
    raw = bytearray(path.read_bytes()); old_strings = 64 + 4 * 64
    raw[old_strings:old_strings] = bytes(64)
    struct.pack_into('<H', raw, 60, 5)
    for index in range(1, 4):
        at = 64 + index * 64 + 24
        offset, = struct.unpack_from('<Q', raw, at)
        struct.pack_into('<Q', raw, at, offset + 64)
    if definition:
        data = struct.pack('<HHHHIII', 1, 0, 1, 1, 0, 20, 0) + struct.pack('<II', name_index, 0)
        kind = 0x6ffffffd
    else:
        data = struct.pack('<HHIII', 1, 1, 0, 16, 0) + struct.pack('<IHHII', 0, 0, 0, name_index, 0)
        kind = 0x6ffffffe
    struct.pack_into('<IIQQQQIIQQ', raw, 64 + 4 * 64, 0, kind, 0, 0, len(raw), len(data), 1, 1, 4, 0)
    raw.extend(data); path.write_bytes(raw)


class SearchStringRelocation(unittest.TestCase):
    def test_rewrite_removes_development_and_cwd_lookup_without_relink(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / 'source'; original = elf(source)
            copy = Path(directory) / 'copied'; shutil.copyfile(source, copy)
            before = hip.elf_search_strings(copy)[0]
            report = hip.relocate_elf(copy, '$ORIGIN')
            self.assertEqual(source.read_bytes(), original)
            self.assertEqual(len(copy.read_bytes()), len(original))
            after = hip.elf_search_strings(copy)[0]
            self.assertEqual(after['value'], '$ORIGIN')
            self.assertNotIn('', after['value'].split(':'))
            self.assertNotEqual(report['original_sha256'], report['sha256'])
            raw = copy.read_bytes(); start = before['offset']; end = start + len(before['value']) + 1
            self.assertEqual(raw[:start], original[:start]); self.assertEqual(raw[end:], original[end:])
            self.assertEqual(raw[start + len('$ORIGIN'):end], bytes(end - start - len('$ORIGIN')))

    def test_rejects_growth_cwd_absolute_and_hardlinked_copies(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'copy'; original = elf(path)
            for replacement in ('', '$ORIGIN:', ':/tmp', '/tmp', '$ORIGIN/a/../../b', '$ORIGIN/' + 'x' * 200):
                with self.subTest(replacement=replacement), self.assertRaises(LabError):
                    hip.relocate_elf(path, replacement)
                self.assertEqual(path.read_bytes(), original)
            os.link(path, Path(directory) / 'linked')
            with self.assertRaises(LabError): hip.relocate_elf(path, '$ORIGIN')
            self.assertEqual(path.read_bytes(), original)

    def test_rejects_search_suffix_sharing_with_needed_or_symbol_strings(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'copy'
            # NEEDED starts before RUNPATH and includes its complete suffix.
            original = elf(path, search='libprotected-prefix/long/build/path:', search_indices=[5], protected=1)
            with self.assertRaisesRegex(LabError, 'overlaps another'):
                hip.relocate_elf(path, '$ORIGIN')
            self.assertEqual(path.read_bytes(), original)
            # NEEDED begins inside the rewritten RUNPATH.
            elf(path, protected=10)
            with self.assertRaisesRegex(LabError, 'overlaps another'):
                hip.elf_search_strings(path)
            # Two distinct search strings share a suffix.
            elf(path, search_indices=[1, 5])
            with self.assertRaisesRegex(LabError, 'overlap each other'):
                hip.elf_search_strings(path)

    def test_gnu_version_strings_cannot_share_rewritten_search_suffix(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'copy'
            for definition in (False, True):
                elf(path); version_table(path, definition=definition, name_index=0)
                hip.relocate_elf(path, '$ORIGIN')
                elf(path); version_table(path, definition=definition, name_index=5)
                original = path.read_bytes()
                with self.assertRaisesRegex(LabError, 'overlaps another'):
                    hip.relocate_elf(path, '$ORIGIN')
                self.assertEqual(path.read_bytes(), original)

    def test_rejects_truncated_or_non_elf_and_symlink_targets(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'copy'
            for raw in (b'x', b'\x7fELF' + bytes(100)):
                path.write_bytes(raw)
                with self.assertRaises(LabError): hip.elf_search_strings(path)
            elf(path); link = Path(directory) / 'link'; link.symlink_to(path)
            with self.assertRaises(LabError): hip.relocate_elf(link, '$ORIGIN')


class LauncherPolicy(unittest.TestCase):
    def test_clean_environment_preserves_argument_boundaries_and_paths_with_spaces(self):
        with tempfile.TemporaryDirectory(prefix='HIP deployment ') as directory:
            root = Path(directory)
            with patch.dict(os.environ, {'LD_PRELOAD': '/tmp/inject.so', 'HSA_OVERRIDE_GFX_VERSION': '9.0.0',
                                         'ROCM_PATH': '/wrong', 'HIP_VISIBLE_DEVICES': '0'}), \
                 patch('os.execve') as execute, patch('sys.argv', ['launcher', '--version', 'a b']):
                exec(compile(hip.launcher('llama-cli'), str(root / 'llama-cli'), 'exec'), {'__file__': str(root / 'llama-cli')})
            binary, args, environment = execute.call_args.args
            self.assertEqual(binary, root / 'bin/llama-cli')
            self.assertEqual(args, [str(binary), '--version', 'a b'])
            self.assertEqual(set(environment), {'PATH', 'LANG', 'LD_LIBRARY_PATH'})
            self.assertEqual(environment['LD_LIBRARY_PATH'].split(':')[0], str(root / 'bin'))
            self.assertNotIn('', environment['LD_LIBRARY_PATH'].split(':'))

    def test_loader_parser_covers_private_paths_with_spaces_and_rejects_missing_edges(self):
        libraries = ['libggml-hip.so.1', 'libhipblas.so.3', 'librocblas.so.5', 'libamdhip64.so.7']
        text = ''.join(f'\t{name} => /private path/with spaces/{name} (0x123a)\n' for name in libraries)
        rows = hip.loader_dependencies(text)
        self.assertEqual(len(rows), 4)
        self.assertTrue(all(path.startswith('/private path/with spaces/') for _, path in rows))
        with self.assertRaises(LabError): hip.loader_dependencies('libc.so.6 => /usr/lib/libc.so.6 (0x123)')
        with self.assertRaises(LabError): hip.loader_dependencies(text + 'libinjected.so => not found\n')

    def test_no_gpu_startup_refuses_root_or_accessible_device_before_subprocess(self):
        with tempfile.TemporaryDirectory() as directory, patch.object(hip, 'verify_deployment', return_value={}), \
             patch.object(hip.subprocess, 'run') as execute:
            with patch('os.geteuid', return_value=0), self.assertRaises(LabError):
                hip.startup(Path(directory))
            with patch('os.geteuid', return_value=1000), patch('os.access', return_value=True), self.assertRaises(LabError):
                hip.startup(Path(directory))
            execute.assert_not_called()


class RuntimeAndNoticeIntegrity(unittest.TestCase):
    def test_runtime_checks_records_missing_files_and_conflicting_shared_namespace(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            records = {}
            for name, payload in [('_rocm_sdk_core/lib/core.so', b'core'),
                                  ('_rocm_sdk_libraries/lib/blas.so', b'blas'),
                                  ('_rocm_sdk_libraries/__init__.py', b'')]:
                path = root / name; path.parent.mkdir(parents=True, exist_ok=True); path.write_bytes(payload)
                records[name] = (name, 'sha256=' + base64.urlsafe_b64encode(sha256(payload).digest()).decode().rstrip('='), str(len(payload)))
            for name in hip.PACKAGES:
                distribution = root / (name.replace('-', '_') + '-' + hip.VERSION + '.dist-info'); distribution.mkdir()
                (distribution / 'METADATA').write_text(f'Name: {name}\nVersion: {hip.VERSION}\n')
                selected = [records['_rocm_sdk_core/lib/core.so']] if name.endswith('-core') else [records['_rocm_sdk_libraries/__init__.py']]
                if name.endswith('-libraries'): selected.append(records['_rocm_sdk_libraries/lib/blas.so'])
                with (distribution / 'RECORD').open('w', newline='') as stream: csv.writer(stream).writerows(selected)
            selected, packages = hip.runtime_sources(root)
            self.assertEqual(len(selected), 3); self.assertEqual(len(packages), 3)
            path = root / '_rocm_sdk_core/lib/core.so'; path.write_bytes(b'changed')
            with self.assertRaisesRegex(LabError, 'differs'): hip.runtime_sources(root)
            path.write_bytes(b'core'); path.unlink()
            with self.assertRaisesRegex(LabError, 'missing'): hip.runtime_sources(root)
            path.write_bytes(b'core')
            distribution = root / ('rocm_sdk_device_gfx900-' + hip.VERSION + '.dist-info')
            with (distribution / 'RECORD').open('w', newline='') as stream:
                csv.writer(stream).writerow(('_rocm_sdk_libraries/__init__.py', 'sha256=conflicting', '0'))
            with self.assertRaisesRegex(LabError, 'ambiguous'): hip.runtime_sources(root)

    def test_fresh_extraction_requires_reviewed_digest_and_no_gpu_admission(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory); archive = root / 'artifact'; archive.write_bytes(b'x')
            runtime = root / 'base/runtime'; runtime.mkdir(parents=True); destination = root / 'fresh'
            with self.assertRaisesRegex(LabError, 'exact reviewed'):
                hip.fresh_startup(archive, '0' * 64, runtime, destination)
            with patch.object(hip, 'verify_archive', return_value={'source_commit': 'same', 'runtime_included': False}), \
                 patch.object(hip, 'verify_deployment', return_value={'source_commit': 'same'}), \
                 patch.object(hip, 'unprivileged_devices', side_effect=LabError('GPU access refused')):
                with self.assertRaisesRegex(LabError, 'GPU access refused'):
                    hip.fresh_startup(archive, sha256(b'x').hexdigest(), runtime, destination)
            self.assertFalse(destination.exists())

    def test_notices_pin_compiler_text_and_bound_original_staging_links(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory); devel = root / 'devel/_rocm_sdk_devel'; devel.mkdir(parents=True)
            base = root / 'base'; (base / '_rocm_sdk_core').mkdir(parents=True)
            (devel.parent / 'STAGING.json').write_text(json.dumps({'wheel_sha256': hip.DEVEL_SHA256,
                    'development_version': hip.VERSION, 'source_base': str(base)}))
            required = ('hip/LICENSE.md', 'amd_comgr/LICENSE.txt', 'rocr/LICENSE.md', 'rocblas/LICENSE.md',
                        'hipblas/LICENSE.md', 'hipblaslt/LICENSE.md', 'rocsolver/LICENSE.md', 'NOTICES.txt')
            for name in required:
                path = devel / 'share/doc' / name; path.parent.mkdir(parents=True, exist_ok=True); path.write_text('Original notice fixture')
            llvm = devel / 'lib/llvm/include/llvm/Support/LICENSE.TXT'; llvm.parent.mkdir(parents=True); llvm.write_text('LLVM reference')
            compiler = root / 'compiler'; compiler.mkdir(); (compiler / 'LICENSE.TXT').write_bytes(b'original compiler notice')
            notice_hash = sha256(b'original compiler notice').hexdigest()
            with patch.object(hip, 'COMPILER_NOTICES', {'LICENSE.TXT': ('source/LICENSE.TXT', notice_hash)}):
                self.assertTrue(hip.notices(devel, compiler))
                (compiler / 'LICENSE.TXT').write_text('changed')
                with self.assertRaisesRegex(LabError, 'pinned original'): hip.notices(devel, compiler)
                (compiler / 'LICENSE.TXT').write_bytes(b'original compiler notice')
                outside = root / 'outside'; outside.write_text('unrelated file')
                (devel / 'share/doc/escape').symlink_to(outside)
                with self.assertRaisesRegex(LabError, 'escapes'): hip.notices(devel, compiler)


class DeploymentManifest(unittest.TestCase):
    def fixture(self, root):
        (root / 'bin').mkdir()
        for name in hip.NAMES:
            path = root / 'bin' / name
            elf(path, search=hip.SEARCH_PATH, search_indices=[] if name == 'libggml-base.so.1' else None); path.chmod(0o644)
        (root / 'runtime').mkdir(); (root / 'runtime/private-runtime.so').write_bytes(b'AMD private runtime fixture'); (root / 'runtime/private-runtime.so').chmod(0o644)
        (root / 'licenses').mkdir(); (root / 'licenses/notice').write_text('Original upstream notices fixture\n'); (root / 'licenses/notice').chmod(0o644)
        record = {'schema': 1, 'hardware_execution': 'NOT_RUN', 'production_qualified': False,
                  'source_commit': '7d58ebd90fb169f49ef5c55c953ef8c8e1413096', 'native_linked_objects': 143,
                  'files': hip.file_rows(root)}
        (root / hip.DEPLOYMENT_MANIFEST).write_text(json.dumps(record))
        return record

    def test_verification_rejects_content_mode_changes_and_extra_files(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory); self.fixture(root); hip.verify_deployment(root)
            path = root / 'bin/llama-cli'; path.chmod(0o755)
            with self.assertRaises(LabError): hip.verify_deployment(root)
            path.chmod(0o644); hip.verify_deployment(root)
            hidden = root / 'licenses' / hip.DEPLOYMENT_MANIFEST; hidden.write_text('cannot hide nested manifest')
            with self.assertRaises(LabError): hip.verify_deployment(root)

    def test_manifest_rejects_links_special_files_and_hardware_qualification_claims(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory); record = self.fixture(root)
            os.mkfifo(root / 'fifo')
            with self.assertRaises(LabError): hip.file_rows(root)
            (root / 'fifo').unlink(); (root / 'link').symlink_to(root / 'bin/llama-cli')
            with self.assertRaises(LabError): hip.file_rows(root)
            (root / 'link').unlink(); record['production_qualified'] = True
            (root / hip.DEPLOYMENT_MANIFEST).write_text(json.dumps(record))
            with self.assertRaises(LabError): hip.verify_deployment(root)

    def test_export_includes_notices_but_no_private_runtime(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / 'deployment'; root.mkdir(); self.fixture(root)
            output = Path(directory) / 'artifact.tar.gz'
            report = hip.export_artifacts(root, output)
            artifact = verify_archive(output)
            self.assertEqual(artifact['scope'], 'RELOCATED_NATIVE_HIP_APPLICATION_AND_NOTICES')
            self.assertFalse(report['runtime_included']); self.assertFalse(artifact['production_qualified'])
            self.assertTrue(any(r['path'].startswith('licenses/') for r in artifact['files']))
            self.assertFalse(any(r['path'].startswith('runtime/') for r in artifact['files']))
            with self.assertRaises(LabError): hip.export_artifacts(root, output)


if __name__ == '__main__': unittest.main()
