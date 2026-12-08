"""Pinned tar byte bindings and passive loader policy, without running image code.

Tar scans and hashes are real. ELF metadata/loader results are controlled fixtures;
these tests do not constitute runtime initialization or native GPU evidence.
"""
from contextlib import ExitStack
from hashlib import sha256
import io
import json
import os
from pathlib import Path
import subprocess
import tarfile
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch
from rocm import community_loader as loader
from rocm.lab import LabError
from inference.hip_deployment import loader_dependencies


class PassiveLoader(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name);self.runtime=self.root/'runtime';self.runtime.mkdir()
        self.app=self.root/'source-app/artifacts';self.app.mkdir(parents=True)
        self.libs=self.root/'source-libs/artifacts';self.libs.mkdir(parents=True)
        self.output=self.root/'probe'
        self.base={'immutable_image':'docker.io/kyuz0/rocm@sha256:'+'1'*64,
                   'layers':[{'digest':'sha256:'+'b'*64,'size':1}]}
        self.image={'immutable_image':'docker.io/kyuz0/llama@sha256:'+'2'*64,
                    'layers':self.base['layers']+[{'digest':'sha256:'+'c'*64,'size':1} for _ in range(10)]}
        self.first={n:b'\x7fELFfixture-'+n.encode() for n in ('llama-cli','llama-server','llama-bench','libggml-hip.so','libllama.so.0')}
        self.second={'libllama.so.0':self.first['libllama.so.0']}
        self.archive(self.app,9,self.first);self.archive(self.libs,10,self.second)
        self.needed=['libamdhip64.so.7','libhipblas.so.3','librocblas.so.5']
        files=[]
        for name in self.needed:
            path=self.runtime/'opt/rocm/lib'/name;path.parent.mkdir(parents=True,exist_ok=True)
            path.write_bytes(b'\x7fELFruntime-'+name.encode())
            files.append({'path':path.relative_to(self.runtime).as_posix(),'sha256':loader.hash_file(path)})
        self.manifest={'status':'PASS','image':self.base['immutable_image'],'ordered_layers':self.base['layers'],
                       'regular_files':files,'links':[]}
        self.write_manifest()

    def archive(self,root,index,members):
        blob=root.parent/'layer.tar.gz'
        for path in root.iterdir():path.unlink()
        with tarfile.open(blob,'w:gz') as archive:
            for name,data in members.items():
                item=tarfile.TarInfo(('usr/local/bin/' if index==9 else 'usr/local/lib/')+name)
                item.size=len(data);archive.addfile(item,io.BytesIO(data));(root/name).write_bytes(data)
        self.image['layers'][index]={'digest':'sha256:'+loader.hash_file(blob),'size':blob.stat().st_size}

    def write_manifest(self):
        (self.runtime/'RUNTIME.json').write_text(json.dumps(self.manifest))

    def dynamic(self,path):
        if path.name=='libggml-hip.so':return self.needed,None
        if path.name.startswith('libllama'):return [],'libllama.so.0'
        if path.name.startswith('libsame'):return [],'libsame.so.0'
        return ['libllama.so.0'],None

    def run_result(self,argv,**kwargs):
        self.assertEqual(argv[1],'--list');self.assertEqual(len(argv),3)
        self.assertNotIn('--version',argv);self.assertNotIn('--help',argv)
        self.assertEqual(kwargs['cwd'],'/');self.assertNotIn('LD_PRELOAD',kwargs['env']);self.assertNotIn('LD_AUDIT',kwargs['env'])
        name=Path(argv[-1]).name
        paths={n:self.runtime/'opt/rocm/lib'/n for n in self.needed} if name=='libggml-hip.so' else {'libllama.so.0':self.output/'application/libllama.so.0'}
        text=''.join(f'\t{n} => {p} (0x000001)\n' for n,p in paths.items())
        return subprocess.CompletedProcess(argv,0,text,'')

    def inspect(self,runner=None):
        with ExitStack() as stack:
            stack.enter_context(patch.object(loader,'record',side_effect=lambda profile:self.base if profile.startswith('rocm-') else self.image))
            stack.enter_context(patch.object(loader,'dynamic',side_effect=self.dynamic))
            stack.enter_context(patch.object(loader,'relocate_elf',side_effect=lambda p:{'method':'fixture unchanged','sha256':loader.hash_file(p)}))
            stack.enter_context(patch.object(loader,'run_tool',side_effect=runner or self.run_result))
            stack.enter_context(patch.object(loader.shutil,'disk_usage',return_value=SimpleNamespace(free=100*1024**3)))
            return loader.inspect('6.4.4',self.runtime,self.app,self.libs,self.output)

    def assert_failed_journal(self):
        self.assertFalse((self.output/'PROBE.json').exists())
        self.assertEqual(json.loads((self.output/'FAILED.json').read_text())['status'],'FAIL')

    def test_exact_tar_bindings_deduplicate_identical_originals_without_running_app(self):
        before={p:loader.hash_file(p) for root in (self.app,self.libs) for p in root.iterdir()}
        with patch.dict(os.environ,{'LD_PRELOAD':'fixture-untrusted','LD_AUDIT':'fixture-untrusted'}):result=self.inspect()
        self.assertEqual(result['status'],'PASS');self.assertEqual(len(result['loader_results']),4)
        duplicate=next(row for row in result['application_copies'] if row['name']=='libllama.so.0')
        self.assertEqual(len(duplicate['source_bindings']),2)
        self.assertEqual({row['layer_index'] for row in duplicate['source_bindings']},{9,10})
        self.assertTrue(all(row['binding']=='LOCKED_OCI_TAR_PAYLOAD_SHA256' for row in duplicate['source_bindings']))
        self.assertEqual(result['application_execution'],'NOT_RUN');self.assertEqual(result['runtime_initialization'],'NOT_RUN')
        self.assertEqual(before,{p:loader.hash_file(p) for p in before})

    def test_forged_artifacts_json_cannot_hide_modified_source_elf(self):
        source=self.app/'llama-cli';source.write_bytes(b'\x7fELFaltered')
        (self.app.parent/'ARTIFACTS.json').write_text(json.dumps({'status':'PASS','files':[{'path':source.name,'sha256':loader.hash_file(source)}]}))
        with self.assertRaisesRegex(LabError,'locked tar payload'):self.inspect()
        self.assertFalse(self.output.exists())

    def test_source_blob_digest_and_size_are_exact_image_bindings(self):
        blob=self.app.parent/'layer.tar.gz';raw=blob.read_bytes();blob.write_bytes(raw[:-1]+bytes([raw[-1]^1]))
        with self.assertRaisesRegex(LabError,'source layer digest/size'):self.inspect()
        self.assertFalse(self.output.exists())

    def test_extra_unbound_elf_fails_before_output(self):
        (self.libs/'unbound.so').write_bytes(b'\x7fELFextra')
        with self.assertRaisesRegex(LabError,'absent from locked source layer'):self.inspect()
        self.assertFalse(self.output.exists())

    def test_duplicate_basename_with_different_genuine_layer_payloads_fails(self):
        self.archive(self.libs,10,{'libllama.so.0':b'\x7fELFdifferent-but-layer-bound'})
        with self.assertRaisesRegex(LabError,'differing original ELF bytes'):self.inspect()
        self.assertFalse(self.output.exists())

    def test_existing_soname_alias_requires_identical_relocated_elf_bytes(self):
        self.first['libsame.so']=b'\x7fELFsame';self.second['libsame.so.0']=b'\x7fELFsame'
        self.archive(self.app,9,self.first);self.archive(self.libs,10,self.second)
        result=self.inspect()
        self.assertTrue(any(row['binding']=='EXISTING_IDENTICAL_ELF' for row in result['soname_aliases']))

    def test_differing_soname_alias_cannot_emit_pass(self):
        self.first['libsame.so']=b'\x7fELFone';self.second['libsame.so.0']=b'\x7fELFtwo'
        self.archive(self.app,9,self.first);self.archive(self.libs,10,self.second)
        with self.assertRaisesRegex(LabError,'SONAME alias has differing'):self.inspect()
        self.assert_failed_journal()

    def test_missing_private_abi_and_nonzero_loader_exit_are_preserved_failures(self):
        def failed(argv,**kwargs):return subprocess.CompletedProcess(argv,1,'','fixture missing librocroller.so')
        with self.assertRaisesRegex(LabError,'loader dependency failure'):self.inspect(failed)
        self.assert_failed_journal()
        self.assertIn('missing librocroller',(self.output/'libggml-hip.so.loader.txt').read_text())

    def test_missing_required_edge_cannot_emit_pass(self):
        def missing(argv,**kwargs):return subprocess.CompletedProcess(argv,0,'','')
        with self.assertRaisesRegex(LabError,'lacks required'):self.inspect(missing)
        self.assert_failed_journal()

    def test_host_amd_provider_is_rejected_even_if_loader_returns_success(self):
        def host(argv,**kwargs):
            result=self.run_result(argv,**kwargs)
            result.stdout=result.stdout.replace(str(self.runtime/'opt/rocm/lib/libamdhip64.so.7'),'/usr/lib/x86_64-linux-gnu/libc.so.6')
            return result
        with self.assertRaisesRegex(LabError,'unadmitted runtime/host'):self.inspect(host)
        self.assert_failed_journal()

    def test_private_provider_must_be_bound_in_runtime_manifest(self):
        unbound=self.runtime/'opt/rocm/lib/unbound.so';unbound.write_bytes(b'\x7fELFunbound')
        def injected(argv,**kwargs):
            result=self.run_result(argv,**kwargs)
            result.stdout=result.stdout.replace(str(self.runtime/'opt/rocm/lib/libamdhip64.so.7'),str(unbound))
            return result
        with self.assertRaisesRegex(LabError,'unbound or changed private provider'):self.inspect(injected)
        self.assert_failed_journal()

    def test_ordered_base_layers_and_external_runtime_aliases_are_rejected(self):
        self.manifest['ordered_layers']=[];self.write_manifest()
        with self.assertRaisesRegex(LabError,'exact ROCm base layers'):self.inspect()
        self.manifest['ordered_layers']=self.base['layers'];outside=self.root/'outside';outside.write_bytes(b'outside')
        alias=self.runtime/'alias';alias.symlink_to(outside)
        self.manifest['links']=[{'path':'alias','target':str(outside)}];self.write_manifest()
        with self.assertRaisesRegex(LabError,'canonical relative'):self.inspect()
        self.assertFalse(self.output.exists())

    def test_runtime_receipt_fifo_is_rejected_without_blocking(self):
        receipt=self.runtime/'RUNTIME.json';receipt.unlink();os.mkfifo(receipt)
        with self.assertRaisesRegex(LabError,'regular runtime receipt'):self.inspect()
        self.assertFalse(self.output.exists())

    def test_real_system_inspector_pipe_bounds_and_timeout_cleanup(self):
        import sys
        env={'PATH':'/usr/bin:/bin','LANG':'C'}
        result=loader.run_tool([sys.executable,'-c','print("fixture-pass")'],env=env,timeout=5)
        self.assertEqual(result.returncode,0);self.assertEqual(result.stdout.strip(),'fixture-pass')
        with self.assertRaisesRegex(LabError,'output exceeded'):
            loader.run_tool([sys.executable,'-c','import os;\nwhile True: os.write(1,b"x"*65536)'],env=env,timeout=5)
        with self.assertRaises(subprocess.TimeoutExpired):
            loader.run_tool([sys.executable,'-c','import time;time.sleep(60)'],env=env,timeout=.1)

    def test_default_phase10_required_edges_remain_and_override_is_explicit(self):
        edges=['libggml-hip.so.1','libhipblas.so.3','librocblas.so.5','libamdhip64.so.7']
        text=''.join(f'{name} => /private/{name} (0x123)\n' for name in edges)
        self.assertEqual(len(loader_dependencies(text)),4)
        with self.assertRaises(LabError):loader_dependencies(text.splitlines()[0])
        self.assertEqual(loader_dependencies('libllama.so.0 => /private/libllama.so.0 (0x123)',required={'libllama.so.0'}),[('libllama.so.0','/private/libllama.so.0')])


if __name__=='__main__':unittest.main()
