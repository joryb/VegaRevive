import json
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import tarfile
import io
import unittest
from unittest.mock import patch
from rocm import resources
from rocm.devel_metadata import central_entries
from rocm.lab import LabError
from rocm.hip_devel import extract_archive


def entry(name,compressed=100,uncompressed=200,extra=b''):
    encoded=name.encode()
    return struct.pack('<4s6H3I5H2I',b'PK\x01\x02',20,20,0,8,0,0,0,compressed,uncompressed,len(encoded),len(extra),0,0,0,0,0)+encoded+extra


class BuildResources(unittest.TestCase):
    def test_same_filesystem_requirements_add_and_never_create_directories(self):
        with tempfile.TemporaryDirectory() as t:
            paths={r:str(Path(t)/r) for r in resources.ROLES}
            with patch('rocm.resources.shutil.disk_usage',return_value=type('Disk',(),{'free':resources.GIB+200})()):
                report=resources.plan(paths,dict(build=100,cache=100,artifact=1,tmp=0),available_memory=2*resources.GIB)
            self.assertEqual(report['status'],'BLOCKED');self.assertEqual(len(report['filesystems']),1)
            self.assertEqual(report['filesystems'][0]['required_bytes'],201)
            self.assertEqual(list(Path(t).iterdir()),[]);self.assertFalse(report['host_mutations'])
    def test_environment_overrides_bounds_and_symlink_rejection(self):
        with tempfile.TemporaryDirectory() as t:
            env={'VEGAREVIVE_WORK_ROOT':t,'VEGAREVIVE_CACHE_DIR':str(Path(t)/'other-cache')}
            # Windows may expose TEMP using an8.3 short name. Admission returns
            # the canonical path, so compare canonical identities on both sides.
            self.assertEqual(resources.locations(env)['cache'],str(Path(env['VEGAREVIVE_CACHE_DIR']).resolve()))
            for value in ('relative','',str(resources.REPO)):
                with self.assertRaises(LabError):resources.locations({**env,'VEGAREVIVE_CACHE_DIR':value})
            link=Path(t)/'link'
            try:link.symlink_to(Path(t),target_is_directory=True)
            except OSError:pass
            else:
                with self.assertRaises(LabError):resources.locations({**env,'VEGAREVIVE_BUILD_DIR':str(link/'build')})
            with self.assertRaises(LabError):resources.plan(resources.locations(env),{r:True for r in resources.ROLES})
            report=resources.plan(resources.locations(env),available_memory=0)
            self.assertEqual(report['status'],'BLOCKED')

    def test_direct_plan_rejects_unsafe_paths_and_invalid_memory_evidence(self):
        with tempfile.TemporaryDirectory() as t:
            paths={r:str(Path(t)/r) for r in resources.ROLES}
            for value in ('relative','',str(resources.REPO),'/',None):
                with self.assertRaises(LabError):resources.plan({**paths,'build':value},available_memory=2*resources.GIB)
            for value in (True,float('inf'),float('nan'),-1,2**63):
                with self.assertRaises(LabError):resources.plan(paths,available_memory=value)
            link=Path(t)/'link'
            try:link.symlink_to(Path(t),target_is_directory=True)
            except OSError:return
            with self.assertRaises(LabError):resources.plan({**paths,'build':str(link/'build')},available_memory=2*resources.GIB)

    def test_compiler_scratch_defaults_to_build_and_validates_explicit_override(self):
        with tempfile.TemporaryDirectory() as t:
            build=Path(t)/'build';custom=Path(t)/'scratch'
            self.assertEqual(resources.compiler_tmp_path(build,{}),str((build/'tmp').resolve()))
            self.assertEqual(resources.compiler_tmp_path(build,{'VEGAREVIVE_TMP_DIR':str(custom)}),str(custom.resolve()))
            for value in ('', 'relative', str(resources.REPO)):
                with self.assertRaises(LabError):resources.compiler_tmp_path(build,{'VEGAREVIVE_TMP_DIR':value})


class WheelMetadata(unittest.TestCase):
    def test_zip64_sizes_and_duplicate_truncated_unsafe_records(self):
        extra=struct.pack('<HHQQ',1,16,2957772800,611338721)
        records=central_entries(entry('rocm_sdk_devel/_devel.tar',0xffffffff,0xffffffff,extra))
        self.assertEqual(records[0]['uncompressed_bytes'],2957772800)
        self.assertEqual(records[0]['compressed_bytes'],611338721)
        for data in (entry('a')+entry('a'),entry('../bad'),entry('a')[:-1],entry('a',0xffffffff,0xffffffff),b'bad'):
            with self.assertRaises(ValueError):central_entries(data)
    def test_avfs_cli_rejects_oversize_and_symlink_input(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/'table';p.write_bytes(bytes(160))
            command=[sys.executable,'-m','firmware.smu_tables','AvfsTable_t',str(p)]
            result=subprocess.run(command,capture_output=True,text=True);self.assertEqual(result.returncode,0)
            self.assertFalse(json.loads(result.stdout)['physical_write_authority'])
            p.write_bytes(bytes(4097));self.assertNotEqual(subprocess.run(command,capture_output=True).returncode,0)
            link=Path(t)/'link'
            try:link.symlink_to(p)
            except OSError:return
            self.assertNotEqual(subprocess.run(command[:-1]+[str(link)],capture_output=True).returncode,0)
            p.write_bytes(bytes(160))
            overflow=command+['--base-offset',str(2**63-159)]
            self.assertNotEqual(subprocess.run(overflow,capture_output=True).returncode,0)
            import os
            if hasattr(os,'mkfifo'):
                fifo=Path(t)/'fifo';os.mkfifo(fifo)
                self.assertNotEqual(subprocess.run(command[:-1]+[str(fifo)],capture_output=True,timeout=5).returncode,0)

    def test_development_tar_cannot_escape_or_replace_existing_member(self):
        for names in (['../bad'],['_rocm_sdk_devel/a','_rocm_sdk_devel/a']):
            stream=io.BytesIO()
            with tarfile.open(fileobj=stream,mode='w') as archive:
                for name in names:
                    member=tarfile.TarInfo(name);member.size=1;archive.addfile(member,io.BytesIO(b'x'))
            stream.seek(0)
            with tempfile.TemporaryDirectory() as t:
                with self.assertRaises(LabError):extract_archive(stream,Path(t))

    def test_development_tar_preserves_existing_destination_files(self):
        stream=io.BytesIO()
        with tarfile.open(fileobj=stream,mode='w') as archive:
            member=tarfile.TarInfo('_rocm_sdk_devel/keep');member.size=3
            archive.addfile(member,io.BytesIO(b'new'))
        stream.seek(0)
        with tempfile.TemporaryDirectory() as t:
            target=Path(t)/'_rocm_sdk_devel/keep';target.parent.mkdir();target.write_bytes(b'original')
            with self.assertRaises(LabError):extract_archive(stream,Path(t))
            self.assertEqual(target.read_bytes(),b'original')

    def test_development_tar_rejects_alias_destination_overwrite(self):
        stream=io.BytesIO()
        with tarfile.open(fileobj=stream,mode='w') as archive:
            member=tarfile.TarInfo('_rocm_sdk_devel/keep');member.size=3;archive.addfile(member,io.BytesIO(b'old'))
            member=tarfile.TarInfo('_rocm_sdk_devel/alias');member.type=tarfile.SYMTYPE;member.linkname='.';archive.addfile(member)
            member=tarfile.TarInfo('_rocm_sdk_devel/alias/keep');member.size=3;archive.addfile(member,io.BytesIO(b'new'))
        stream.seek(0)
        with tempfile.TemporaryDirectory() as t:
            # Windows often requires elevated privilege for symlink creation.
            probe=Path(t)/'probe'
            try:probe.symlink_to(Path(t),target_is_directory=True);probe.unlink()
            except OSError:self.skipTest('symlink creation unavailable on this host')
            with self.assertRaises(LabError):extract_archive(stream,Path(t))
            self.assertEqual((Path(t)/'_rocm_sdk_devel/keep').read_bytes(),b'old')


if __name__=='__main__':unittest.main()
