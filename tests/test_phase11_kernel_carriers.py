from hashlib import sha256
import json
from pathlib import Path
import tempfile
import unittest
from rocm.community_runtime import kernel_inventory
from rocm.lab import LabError
from test_phase9_linked import gpu


class KernelCarrierScope(unittest.TestCase):
    def fixture(self,root,raw):
        file=root/'test.co';file.write_bytes(raw)
        (root/'RUNTIME.json').write_text(json.dumps({'regular_files':[{'path':'test.co','sha256':sha256(raw).hexdigest()}]}))
        return file

    def test_native_elf_header_is_static_evidence_only(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);self.fixture(root,gpu())
            row=kernel_inventory(root)
            self.assertEqual(row['status'],'PASS');self.assertEqual(row['input_formats'],{'ELF':1})
            self.assertEqual(row['gpu_execution'],'NOT_RUN')

    def test_wrong_architecture_or_malformed_carrier_cannot_pass(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            for raw in (gpu(0x130),b'CCOB'+bytes(60),b'not an elf'):
                self.fixture(root,raw);result=kernel_inventory(root)
                self.assertEqual(result['status'],'FAIL');self.assertEqual(len(result['failed']),1)

    def test_changed_file_and_outside_manifest_path_fail_before_decoding(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);file=self.fixture(root,gpu());file.write_bytes(b'changed')
            with self.assertRaises(LabError):kernel_inventory(root)
            (root/'RUNTIME.json').write_text(json.dumps({'regular_files':[{'path':'../outside.co','sha256':'0'*64}]}))
            with self.assertRaises(LabError):kernel_inventory(root)


if __name__=='__main__':unittest.main()
