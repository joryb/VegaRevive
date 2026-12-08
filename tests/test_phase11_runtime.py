"""OCI identities and isolation boundaries; fixtures never execute image code."""
from hashlib import sha256
import io
import json
from pathlib import Path
import tarfile
import tempfile
import unittest
from unittest.mock import patch
from urllib.request import Request
from rocm import oci,community
from rocm.lab import LabError


class RegistryMetadata(unittest.TestCase):
    def test_exact_manifest_config_digests_and_no_layers_requested(self):
        config=json.dumps({'os':'linux','architecture':'amd64','config':{'Env':['PATH=/opt/rocm/bin','FAKE_TOKEN=not-exported']}}).encode()
        config_digest='sha256:'+sha256(config).hexdigest()
        manifest=json.dumps({'schemaVersion':2,'config':{'digest':config_digest,'size':len(config)},
            'layers':[{'digest':'sha256:'+'a'*64,'size':300}]}).encode()
        expected='sha256:'+sha256(manifest).hexdigest();seen=[]
        def fake(url,headers=None):
            seen.append(url)
            if 'auth.docker.io' in url:return b'{"token":"ephemeral-public-pull-token"}',{}
            if '/manifests/' in url:return manifest,{'Docker-Content-Digest':expected}
            if url.endswith(config_digest):return config,{}
            raise AssertionError('no layer download permitted in metadata inspection')
        with patch.object(oci,'request',side_effect=fake):r=oci.inspect('kyuz0/research',expected)
        self.assertEqual(r['manifest_digest'],expected)
        self.assertEqual(r['compressed_layer_bytes'],300)
        self.assertEqual(r['image_configuration']['environment_keys'],['FAKE_TOKEN','PATH'])
        self.assertNotIn('not-exported',json.dumps(r));self.assertNotIn('ephemeral-public',json.dumps(r))
        self.assertFalse(r['image_code_executed']);self.assertEqual(len(seen),3)

    def test_invalid_identity_bounds_and_ambiguous_platforms(self):
        for row in [{'digest':'sha256:'+'a'*64,'size':True},{'digest':'bad','size':1}, {'digest':'sha256:'+'a'*64,'size':2**100}]:
            with self.assertRaises(ValueError):oci.descriptor(row)
        with self.assertRaises(ValueError):oci.identity(b'{}','sha256:'+'0'*64)
        for repo,tag in [('other/../repo','tag'),('host.invalid/repo/name','tag'),('kyuz0/repo','../tag')]:
            with self.assertRaises(ValueError):oci.inspect(repo,tag)
        rows=[{'platform':{'os':'linux','architecture':'amd64'},'digest':'sha256:'+'a'*64,'size':1}]*2
        with patch.object(oci,'request',side_effect=[(b'{"token":"test"}',{}),(json.dumps({'manifests':rows}).encode(),{})]):
            with self.assertRaisesRegex(ValueError,'unique'):oci.inspect('kyuz0/repo','tag')

    def test_redirect_never_downgrades_or_forwards_auth_to_cdn(self):
        req=Request('https://registry-1.docker.io/v2/test',headers={'Authorization':'Bearer private-to-registry'})
        with self.assertRaises(ValueError):oci.SecureRedirect().redirect_request(req,None,302,'',{},'http://bad.invalid/blob')
        redirected=oci.SecureRedirect().redirect_request(req,None,302,'',{},'https://cdn.example.invalid/blob')
        self.assertFalse(redirected.has_header('Authorization'))


class SelectedLayers(unittest.TestCase):
    def archive(self,path,members):
        with tarfile.open(path,'w:gz') as out:
            for name,data,kind in members:
                row=tarfile.TarInfo(name);row.type=kind;row.linkname='/outside';row.size=len(data) if kind==tarfile.REGTYPE else 0
                out.addfile(row,io.BytesIO(data) if row.isfile() else None)

    def test_only_explicit_elf_names_extracted_as_nonexecutable_regular_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);blob=root/'layer';self.archive(blob,[('usr/local/lib/libggml-hip.so',b'\x7fELFfixture',tarfile.REGTYPE),
                ('usr/local/bin/llama-cli',b'\x7fELFcli',tarfile.REGTYPE),('usr/local/bin/unrequested',b'other',tarfile.REGTYPE),
                ('usr/local/lib/libggml.so.0',b'',tarfile.SYMTYPE)])
            rows=oci.extract_artifacts(blob,root/'result')
            self.assertEqual({x['path'] for x in rows},{'libggml-hip.so','llama-cli'})
            self.assertEqual((root/'result/llama-cli').stat().st_mode&0o777,0o600)
            self.assertFalse((root/'result/unrequested').exists())

    def test_traversal_unselected_paths_duplicate_names_and_nonelf_fail(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            for i,rows in enumerate([
                [('../escape',b'x',tarfile.REGTYPE)],
                [('unselected/../escape',b'x',tarfile.REGTYPE)],
                [('usr/local/bin/llama-cli',b'x',tarfile.REGTYPE)],
                [('same',b'x',tarfile.REGTYPE),('same',b'y',tarfile.REGTYPE)],
                [('usr/local/bin/llama-cli',b'',tarfile.CHRTYPE)]
            ]):
                blob=root/str(i);self.archive(blob,rows)
                with self.assertRaises(ValueError):oci.extract_artifacts(blob,root/('result'+str(i)))
            self.assertFalse((root.parent/'escape').exists())


class DeploymentBoundaries(unittest.TestCase):
    def test_all_profiles_are_immutable_and_cannot_grant_hardware_qualification(self):
        document=community.load();self.assertEqual(len(document['images']),7)
        for name in document['images']:
            row=community.record(name)
            self.assertIn('@sha256:',row['immutable_image'])
            self.assertEqual(row['hardware_execution'],'NOT_RUN');self.assertFalse(row['layers_downloaded'])
        with self.assertRaises(LabError):community.record('latest')

    def test_resources_and_missing_rootless_runtime_fail_before_creating_state(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)/'private'
            with patch.object(community.shutil,'which',return_value=None):
                report=community.plan('llama-7.2.1',root)
                self.assertEqual(report['status'],'BLOCKED')
                with self.assertRaises(LabError):community.acquire('llama-7.2.1',root)
            self.assertFalse(root.exists());self.assertFalse(report['host_security_changes'])

    def test_version_sandbox_has_no_host_home_network_or_gpu_passthrough(self):
        with tempfile.TemporaryDirectory() as tmp:
            output=Path(tmp)/'output';output.mkdir(mode=0o700)
            with patch.object(community.shutil,'which',return_value='/usr/bin/podman'):
                r=community.sandbox('llama-6.4.4',Path(tmp)/'store',output)
            argv=r['argv']
            for flag in ['--network=none','--read-only','--cap-drop=ALL','--security-opt=no-new-privileges','--pull=never']:
                self.assertIn(flag,argv)
            self.assertFalse(any(x.startswith(('--device','--volume','--privileged','--ipc=host','--network=host')) for x in argv))
            self.assertEqual(r['hardware_admission'],'NOT_GRANTED');self.assertEqual(r['execution'],'NOT_RUN')


if __name__=='__main__':unittest.main()
