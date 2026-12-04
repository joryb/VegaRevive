from hashlib import sha256
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from zipfile import ZipFile
from inference.comfy.environment import specification,origin,wheel,inventory,verify,remove,MARKER


class EnvironmentIntegrity(unittest.TestCase):
    def test_lock_contains_native_packages_and_no_unpinned_upgrade(self):
        full,rows=specification('full');_,core=specification('headless-api')
        self.assertEqual(len(rows),80);self.assertEqual(len(core),68)
        self.assertEqual(full['torch_version'],'2.12.0+rocm10.1.0a20260823')
        self.assertIn('amd-torchvision-device-gfx900',{r['name'] for r in core})
        for bad in ('file:///tmp/evil.whl','http://files.pythonhosted.org/a','https://evil.example/a'):
            with self.assertRaises(ValueError):origin(bad)
    def test_malformed_wheels_hash_and_expansion_validation(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/'fixture.whl'
            with ZipFile(p,'w') as z:z.writestr('../escaped',b'x')
            row={'name':'fixture','bytes':p.stat().st_size,'sha256':sha256(p.read_bytes()).hexdigest()}
            with self.assertRaises(ValueError):wheel(p,row)
            with ZipFile(p,'w') as z:z.writestr('fixture.py',b'value=1\n')
            row.update(bytes=p.stat().st_size,sha256=sha256(p.read_bytes()).hexdigest())
            self.assertEqual(wheel(p,row),8)
            row['sha256']='0'*64
            with self.assertRaises(ValueError):wheel(p,row)
    def test_removal_preserves_changed_and_untracked_files(self):
        with tempfile.TemporaryDirectory() as t:
            d=Path(t)/'managed';d.mkdir(mode=0o700);(d/'package.py').write_text('original')
            receipt={'marker':MARKER,'status':'STAGED_EXPERIMENTAL','files':inventory(d)}
            (d/'VEGAREVIVE-ENV.json').write_text(json.dumps(receipt))
            self.assertEqual(verify(d)['status'],'PASS')
            (d/'keep.txt').write_text('user data')
            with self.assertRaises(ValueError):remove(d)
            self.assertTrue((d/'keep.txt').exists());(d/'keep.txt').unlink()
            (d/'package.py').write_text('changed')
            with self.assertRaises(ValueError):remove(d)
            (d/'package.py').write_text('original');self.assertEqual(remove(d)['status'],'PASS');self.assertFalse(d.exists())

    def test_real_isolated_fixture_install_verify_and_remove(self):
        import subprocess,sys,shutil
        from inference.comfy.environment import stage
        with tempfile.TemporaryDirectory() as t:
            root=Path(t);base=root/'base'
            subprocess.run([sys.executable,'-m','venv','--without-pip',str(base)],check=True,timeout=30)
            site=next(base.glob('lib/python*/site-packages'));metadata=site/'torch-0.0.dist-info';metadata.mkdir()
            (metadata/'METADATA').write_text('Metadata-Version: 2.1\nName: torch\nVersion: 0.0\n')
            cache=root/'cache';cache.mkdir();p=cache/'vr_fixture-1.0-py3-none-any.whl'
            with ZipFile(p,'w') as z:
                members={'vr_fixture.py':'value = 42\n','vr_fixture-1.0.dist-info/METADATA':'Metadata-Version: 2.1\nName: vr-fixture\nVersion: 1.0\n',
                         'vr_fixture-1.0.dist-info/WHEEL':'Wheel-Version: 1.0\nGenerator: VegaRevive fixture\nRoot-Is-Purelib: true\nTag: py3-none-any\n'}
                members['vr_fixture-1.0.dist-info/RECORD']=''.join(n+',,\n' for n in [*members,'vr_fixture-1.0.dist-info/RECORD'])
                for name,data in members.items():z.writestr(name,data)
            row={'name':'vr-fixture','file':p.name,'bytes':p.stat().st_size,'sha256':sha256(p.read_bytes()).hexdigest()}
            dest=root/'extension'
            with patch('inference.comfy.environment.specification',return_value=({'torch_version':'0.0'},[row])):
                result=stage('headless-api',cache,base,dest)
            self.assertEqual(result['status'],'PASS');self.assertEqual(result['staging_status'],'STAGED_EXPERIMENTAL')
            self.assertEqual((next(dest.glob('lib/python*/site-packages'))/'vr_fixture.py').read_text(),'value = 42\n')
            self.assertEqual(remove(dest)['status'],'PASS');self.assertTrue(base.exists())
