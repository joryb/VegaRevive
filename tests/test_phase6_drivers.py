"""Driver research regression fixtures contain no proprietary package bytes."""
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch, Mock
from zipfile import ZipFile
from drivers.windows.research import inspect
from drivers.windows.package import extracted

INF=b'''[Version]
Signature="$Windows NT$"
DriverVer=10/12/2017,22.19.640.2
CatalogFile=sample.cat
[Manufacturer]
AMD=ATI.Mfg,NTamd64.10.0
[ATI.Mfg.NTamd64.10.0]
%V320%=Install,PCI\\VEN_1002&DEV_6860&REV_01
[Strings]
V320="Radeon Pro V320"
AMD6860.0="Radeon Instinct MI25"
'''

class DriverResearch(unittest.TestCase):
    def test_active_revision_matching_is_not_product_label(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/'driver.zip'
            with ZipFile(path,'w') as z:
                z.writestr('sample.inf',INF);z.writestr('sample.cat',b'SYNTHETIC');z.writestr('driver.dll',b'unselected')
            r=inspect(path)
            self.assertEqual(r['native_6860_revisions_matched'],['01'])
            self.assertFalse(r['matches']['PCI\\VEN_1002&DEV_6860&REV_00'])
            self.assertEqual(r['signature_trust'],'NOT_RUN')
            self.assertTrue(r['infs'][0]['native_id_or_product_labels'])
            with extracted(path,models_only=True) as folder:
                self.assertFalse((folder/'driver.dll').exists())
                self.assertTrue((folder/'sample.cat').exists())

    def test_models_only_still_rejects_unselected_traversal(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/'driver.zip'
            with ZipFile(path,'w') as z:z.writestr('../outside.dll',b'bad');z.writestr('good.inf',INF)
            with self.assertRaises(ValueError):
                inspect(path)

    def test_legacy_unselected_unknown_size_is_not_trusted_for_required_member(self):
        def listing(name):
            def run(args,stdout,**kwargs):
                stdout.write(('----------\nPath = '+name+'\nSize = \n\n').encode())
                return Mock(returncode=0)
            return run
        with tempfile.TemporaryDirectory() as d:
            source=Path(d)/'driver.exe';source.write_bytes(b'EXPLICIT_SYNTHETIC_ARCHIVE')
            proc=Mock(returncode=0);proc.poll.return_value=0
            with patch('drivers.windows.package.subprocess.run',side_effect=listing('unused.dl_')),patch('drivers.windows.package.subprocess.Popen',return_value=proc):
                with extracted(source,Path('/trusted/7z'),models_only=True):pass
            for name in ('selected.inf','selected.cat'):
                with patch('drivers.windows.package.subprocess.run',side_effect=listing(name)),self.assertRaisesRegex(ValueError,'unknown size'):
                    with extracted(source,Path('/trusted/7z'),models_only=True):pass
