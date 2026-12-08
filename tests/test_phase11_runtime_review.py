"""Security regressions using real bounded streams and local process harnesses.

Harness processes test our supervisor only; no image/runtime/GPU execution is
represented by these tests. Podman admission is separately blocked on this host.
"""
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile
import time
from types import SimpleNamespace
import unittest
from unittest.mock import patch
from rocm import community,oci
from rocm.lab import LabError


class TarBounds(unittest.TestCase):
    def test_forged_pax_and_longname_headers_rejected_before_body_allocation(self):
        for kind,size in [(tarfile.XHDTYPE,2**30),(tarfile.XGLTYPE,2**30),(tarfile.GNUTYPE_LONGNAME,2**30)]:
            header=tarfile.TarInfo('extension');header.type=kind;header.size=size
            with tempfile.TemporaryDirectory() as tmp:
                blob=Path(tmp)/'layer';blob.write_bytes(header.tobuf())
                with self.assertRaisesRegex(ValueError,'metadata|longname'):
                    with oci.safe_members(blob) as members:list(members)

    def test_unselected_expansion_and_nested_extension_records_are_charged(self):
        with tempfile.TemporaryDirectory() as tmp:
            blob=Path(tmp)/'layer'
            with tarfile.open(blob,'w:gz') as archive:
                item=tarfile.TarInfo('unselected');item.size=65536
                archive.addfile(item,io.BytesIO(b'x'*item.size))
            with self.assertRaisesRegex(ValueError,'expanded stream'):
                with oci.safe_members(blob,max_expanded=32768) as members:list(members)
            header=tarfile.TarInfo('long');header.type=tarfile.GNUTYPE_LONGNAME;header.size=2
            blob.write_bytes((header.tobuf()+b'x\0'+b'\0'*510)*20+b'\0'*1024)
            with self.assertRaisesRegex(ValueError,'nested'):
                with oci.safe_members(blob) as members:list(members)

    def test_sparse_and_oversized_unselected_members_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            blob=Path(tmp)/'layer'
            for kind in (tarfile.REGTYPE,tarfile.GNUTYPE_SPARSE):
                item=tarfile.TarInfo('unselected');item.type=kind;item.size=65536
                blob.write_bytes(item.tobuf()+b'\0'*1024)
                with self.assertRaisesRegex(ValueError,'member budget|sparse'):
                    with oci.safe_members(blob,max_member=32768) as members:list(members)

    def test_pax_sparse_maps_rejected_before_tarfile_parses_out_of_header_map(self):
        with tempfile.TemporaryDirectory() as tmp:
            blob=Path(tmp)/'layer'
            for headers in [{'GNU.sparse.major':'1','GNU.sparse.minor':'0'},
                            {'GNU.sparse.map':'0,1'}, {'GNU.sparse.size':'100'}]:
                with tarfile.open(blob,'w',format=tarfile.PAX_FORMAT) as archive:
                    item=tarfile.TarInfo('unselected');item.pax_headers=headers
                    archive.addfile(item)
                with self.assertRaisesRegex(ValueError,'sparse layer entries'):
                    with oci.safe_members(blob) as members:list(members)

    def test_disk_reserve_rechecked_during_actual_extraction_writes(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);blob=root/'layer';payload=b'\x7fELF'+b'x'*(2*1024**2)
            with tarfile.open(blob,'w:gz') as archive:
                item=tarfile.TarInfo('usr/local/bin/llama-cli');item.size=len(payload)
                archive.addfile(item,io.BytesIO(payload))
            enough=SimpleNamespace(free=oci.RESERVE+len(payload)+1024)
            low=SimpleNamespace(free=oci.RESERVE+500)
            with patch.object(oci.shutil,'disk_usage',side_effect=[enough,enough,low]):
                with self.assertRaisesRegex(ValueError,'reserve'):oci.extract_artifacts(blob,root/'out')
            self.assertEqual((root/'out/llama-cli').stat().st_size,1024**2)


class PullSupervisor(unittest.TestCase):
    def run_process(self,root,script,*,disk=None):
        with patch.object(community,'plan',return_value={'status':'PASS','image':'fixture@sha256:'+'a'*64}),\
             patch.object(community,'podman_prefix',return_value=[sys.executable,'-c',script]),\
             patch.object(community.shutil,'disk_usage',side_effect=disk or (lambda _:SimpleNamespace(free=20*1024**3))):
            return community.acquire('llama-7.2.1',root)

    def test_child_environment_is_private_explicit_and_preserves_actual_home(self):
        keys=['HOME','HTTP_PROXY','CONTAINER_HOST','CONTAINERS_CONF','CONTAINERS_REGISTRIES_CONF',
              'CONTAINERS_STORAGE_CONF','XDG_CONFIG_HOME','DOCKER_CONFIG','REGISTRY_AUTH_FILE']
        script='import os,json; print(json.dumps({k:os.environ.get(k) for k in '+repr(keys)+'}))'
        with tempfile.TemporaryDirectory() as tmp,patch.dict(os.environ,{'HTTP_PROXY':'fixture-secret','CONTAINER_HOST':'fixture-remote'}):
            root=Path(tmp)/'private';self.run_process(root,script)
            observed=json.loads((root/'pull.log').read_text())
            self.assertEqual(observed['HOME'],os.environ.get('HOME'))
            self.assertIsNone(observed['HTTP_PROXY']);self.assertIsNone(observed['CONTAINER_HOST'])
            for key in keys[3:]:self.assertTrue(observed[key].startswith(str(root)+'/'))
            self.assertEqual((root/'auth.json').stat().st_mode&0o777,0o600)
            self.assertEqual(json.loads((root/'auth.json').read_text()),{'auths':{}})
        with patch.object(community.shutil,'which',return_value='/usr/bin/podman'):
            self.assertIn('--remote=false',community.podman_prefix(Path('/private')))

    def test_spawn_oserror_always_retains_failure_journal_and_bounded_log(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)/'private'
            with patch.object(community,'plan',return_value={'status':'PASS','image':'fixture@sha256:'+'a'*64}),\
                 patch.object(community,'podman_prefix',return_value=['/nonexistent/phase11-podman']):
                with self.assertRaises(LabError):community.acquire('llama-7.2.1',root)
            journal=json.loads((root/'ACQUISITION.json').read_text())
            self.assertEqual(journal['status'],'FAIL');self.assertIsNone(journal['exit_code'])
            self.assertFalse(journal['image_code_executed']);self.assertEqual((root/'pull.log').stat().st_size,0)

    def test_actual_log_flood_is_stopped_at_four_mib(self):
        script='import os;\nwhile True: os.write(1,b"x"*65536)'
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)/'private'
            with self.assertRaisesRegex(LabError,'log exceeded'):self.run_process(root,script)
            self.assertEqual((root/'pull.log').stat().st_size,4*1024**2)
            journal=json.loads((root/'ACQUISITION.json').read_text());self.assertEqual(journal['status'],'FAIL')
            self.assertLess(journal['elapsed_s'],10)

    def test_parent_exit_cannot_leave_owned_descendant_holding_output_open(self):
        script='import subprocess,sys; p=subprocess.Popen([sys.executable,"-c","import time; time.sleep(60)"]); print(p.pid,flush=True)'
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)/'private';result=self.run_process(root,script)
            pid=int((root/'pull.log').read_text());self.assertLess(result['elapsed_s'],5)
            stat=Path('/proc')/str(pid)/'stat'
            self.assertTrue(not stat.exists() or stat.read_text().split()[2]=='Z')

    def test_disk_reserve_failure_stops_process_and_is_journaled(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)/'private'
            with self.assertRaisesRegex(LabError,'reserve'):
                self.run_process(root,'import time; time.sleep(60)',disk=lambda _:SimpleNamespace(free=community.RESERVE-1))
            self.assertEqual(json.loads((root/'ACQUISITION.json').read_text())['status'],'FAIL')


if __name__=='__main__':unittest.main()
