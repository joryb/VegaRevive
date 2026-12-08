"""Exact prior-SDK artifact reuse using synthetic archives, never image binaries."""
from contextlib import ExitStack,contextmanager
from hashlib import sha256
import io
import json
import os
from pathlib import Path
import tarfile
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch
from sdk import bundle
from rocm.lab import LabError


class SDKArtifactReuse(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name);self.repo=self.root/'repo';self.repo.mkdir()
        (self.repo/'benchmarks/phase10').mkdir(parents=True);(self.repo/'inference').mkdir()
        self.llama_commit='a'*40;self.old_commit='b'*40;self.new_commit='c'*40
        (self.repo/'inference/model-lock.json').write_text(json.dumps({'llama_commit':self.llama_commit}))
        self.source=self.root/'source.md';self.source.write_text('New source fixture\n')
        self.prior=self.root/'prior.tar.gz';self.output=self.root/'new.tar.gz'
        self.payloads={'bin/llama/'+name:b'\x7fELFsynthetic-'+name.encode() for name in bundle.LLAMA_EXECUTABLES|bundle.LLAMA_LIBRARIES}
        self.payloads.update({'bin/llama/LICENSE':b'MIT License\nFixture redistribution notice\n',
            'bin/llama/licenses/LICENSE-jsonhpp':b'Original third-party license fixture\n',
            'bin/llama/licenses/ADDITIONAL-NOTICE':b'Additional retained notice\n',
            'docs/old-only.md':b'Old source must not be reused\n'})
        self.write_prior()

    def write_prior(self,*,commit=None,llama_commit=None,invalid_manifest=False):
        artifacts=[]
        with tarfile.open(self.prior,'w:gz') as archive:
            for name,data in sorted(self.payloads.items()):
                mode=0o755 if name.removeprefix('bin/llama/') in bundle.LLAMA_EXECUTABLES else 0o644
                bundle.add(archive,name,data,mode)
                artifacts.append({'path':name,'bytes':len(data),'mode':mode,'sha256':sha256(data).hexdigest()})
            manifest={'schema':1,'hardware_certification':'NOT_RUN','commit':commit or self.old_commit,
                'llama_cpp_commit':llama_commit or self.llama_commit,'artifacts':artifacts}
            if invalid_manifest:manifest['artifacts'][0]['sha256']='0'*64
            bundle.add(archive,bundle.MANIFEST,json.dumps(manifest).encode(),0o644)
        self.expected={'schema':1,'status':'PASS','version':'0.10.0-dev','sha256':bundle.hash_file(self.prior),
                       'bytes':self.prior.stat().st_size,'commit':self.old_commit}
        (self.repo/'benchmarks/phase10/sdk.json').write_text(json.dumps(self.expected))

    @contextmanager
    def context(self):
        with ExitStack() as stack:
            stack.enter_context(patch.object(bundle,'ROOT',self.repo))
            stack.enter_context(patch.object(bundle,'source_files',side_effect=lambda:(self.new_commit,{'docs/new.md':self.source})))
            stack.enter_context(patch.object(bundle,'stage_plan',return_value={'version':'fixture','hardware_certification':'NOT_RUN'}))
            stack.enter_context(patch.object(bundle.shutil,'disk_usage',return_value=SimpleNamespace(free=20*1024**3)))
            yield

    def reuse(self,output=None):
        with self.context():return bundle.package(output or self.output,llama_sdk=self.prior)

    def test_exact_artifacts_and_all_notices_reused_deterministically_original_unchanged(self):
        prior_raw=self.prior.read_bytes();one=self.reuse();other=self.root/'other.tar.gz';two=self.reuse(other)
        self.assertEqual(one['sha256'],two['sha256']);self.assertEqual(self.output.read_bytes(),other.read_bytes())
        manifest=bundle.verify(self.output)
        self.assertEqual(manifest['commit'],self.new_commit);self.assertEqual(manifest['llama_cpp_commit'],self.llama_commit)
        self.assertEqual(manifest['llama_reuse_provenance'],{'sdk_sha256':self.expected['sha256'],
            'sdk_source_commit':self.old_commit,'scope':'EXACT_PREVIOUSLY_VERIFIED_ARTIFACT_REUSE','recompiled':False})
        expected={name for name in self.payloads if name.startswith('bin/llama/')}|{'docs/new.md'}
        self.assertEqual({row['path'] for row in manifest['artifacts']},expected)
        with tarfile.open(self.output,'r:gz') as archive:
            for name in expected-{'docs/new.md'}:
                item=archive.getmember(name)
                with archive.extractfile(item) as stream:self.assertEqual(stream.read(),self.payloads[name])
                self.assertEqual(item.mode,0o755 if name.removeprefix('bin/llama/') in bundle.LLAMA_EXECUTABLES else 0o644)
        self.assertEqual(self.prior.read_bytes(),prior_raw)
        self.assertEqual({p.name for p in self.root.iterdir()},{'repo','source.md','prior.tar.gz','new.tar.gz','other.tar.gz'})

    def test_existing_package_api_delegates_unchanged_and_conflicting_flags_fail(self):
        output=self.root/'legacy';native=self.root/'native';build=self.root/'build';vram=self.root/'vram'
        with patch.object(bundle,'_package',return_value={'legacy':True}) as original:
            self.assertEqual(bundle.package(output,native,build,vram),{'legacy':True})
            original.assert_called_once_with(output,native,build,vram)
        with self.context(),self.assertRaisesRegex(LabError,'choose a build'):
            bundle.package(self.output,llama=self.root/'build',llama_sdk=self.prior)
        self.assertFalse(self.output.exists())

    def test_changed_archive_hash_and_exact_size_fail_before_output(self):
        raw=self.prior.read_bytes();self.prior.write_bytes(raw[:-1]+bytes([raw[-1]^1]))
        with self.assertRaisesRegex(LabError,'exact prior'):self.reuse()
        self.assertFalse(self.output.exists())
        self.prior.write_bytes(raw+b'extra')
        with self.assertRaisesRegex(LabError,'exact-size'):self.reuse()
        self.assertFalse(self.output.exists())

    def test_wrong_source_commit_or_llama_pin_rejected(self):
        for changes in ({'commit':'d'*40},{'llama_commit':'e'*40}):
            self.write_prior(**changes)
            with self.assertRaisesRegex(LabError,'source binding differs'):self.reuse()
            self.assertFalse(self.output.exists())

    def test_complete_executable_library_and_notice_set_required(self):
        for name in ['bin/llama/llama-bench','bin/llama/libggml-vulkan.so.1',
                     'bin/llama/LICENSE','bin/llama/licenses/LICENSE-jsonhpp']:
            with self.subTest(name=name):
                data=self.payloads.pop(name);self.write_prior()
                with self.assertRaisesRegex(LabError,'required llama artifacts and notices'):self.reuse()
                self.assertFalse(self.output.exists());self.payloads[name]=data

    def test_unknown_llama_members_and_nested_notice_paths_are_rejected(self):
        for name in ['bin/llama/credentials.env','bin/llama/libunexpected.so','bin/llama/licenses/nested/NOTICE']:
            with self.subTest(name=name):
                self.payloads[name]=b'not admitted';self.write_prior()
                with self.assertRaisesRegex(LabError,'unpermitted llama member'):self.reuse()
                self.assertFalse(self.output.exists());self.payloads.pop(name)

    def test_bad_redistribution_license_or_manifest_creates_no_output(self):
        original=self.payloads['bin/llama/LICENSE'];self.payloads['bin/llama/LICENSE']=b'Unknown license\n';self.write_prior()
        with self.assertRaisesRegex(LabError,'permitted artifact set'):self.reuse()
        self.assertFalse(self.output.exists());self.payloads['bin/llama/LICENSE']=original
        self.write_prior(invalid_manifest=True)
        with self.assertRaisesRegex(LabError,'manifest does not match'):self.reuse()
        self.assertFalse(self.output.exists())

    def test_special_archive_inputs_rejected_without_blocking_or_output(self):
        raw=self.prior.read_bytes();self.prior.unlink();os.mkfifo(self.prior)
        with self.assertRaisesRegex(LabError,'regular exact-size'):self.reuse()
        self.assertFalse(self.output.exists());self.prior.unlink()
        target=self.root/'target.tar.gz';target.write_bytes(raw);self.prior.symlink_to(target)
        with self.assertRaisesRegex(LabError,'exact prior'):self.reuse()
        self.assertFalse(self.output.exists());self.assertEqual(target.read_bytes(),raw)

    def test_source_archive_change_between_verification_and_copy_fails_cleanly(self):
        original=bundle.safe_members
        @contextmanager
        def mutating(path,**kwargs):
            with original(path,**kwargs) as members:yield members
            with path.open('ab') as stream:stream.write(b'changed after verification')
        with patch.object(bundle,'safe_members',side_effect=mutating),self.assertRaisesRegex(LabError,'exact-size'):
            self.reuse()
        self.assertFalse(self.output.exists())
        self.assertEqual({p.name for p in self.root.iterdir()},{'repo','source.md','prior.tar.gz'})

    def test_existing_output_is_preserved_and_repository_output_rejected(self):
        self.output.write_bytes(b'valuable output')
        with self.assertRaisesRegex(LabError,'new output'):self.reuse()
        self.assertEqual(self.output.read_bytes(),b'valuable output')
        actual_repo=Path(bundle.__file__).resolve().parents[1]
        forbidden=actual_repo/'should-not-create-sdk.tar.gz'
        with self.assertRaisesRegex(LabError,'outside the source tree'):self.reuse(forbidden)
        self.assertFalse(forbidden.exists())


if __name__=='__main__':unittest.main()
