"""Evidence integrity and exhaustive CPU oracle for the independent experiment."""
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from rocm import community_audit as audit
from rocm.lab import LabError


class AcquisitionIntegrity(unittest.TestCase):
    def test_verified_and_failed_acquisitions_remain_distinct(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp); data = b'license retained without importing source'
            (root/'sample-license').write_bytes(data)
            rows = [{'name': 'sample-license', 'status': 'PASS', 'bytes': len(data),
                     'sha256': sha256(data).hexdigest()},
                    {'name': 'missing-compare', 'status': 'FAILED', 'error': 'HTTP 404'}]
            (root/'acquisitions.json').write_text(json.dumps(rows))
            result = audit.acquisitions(root)
            self.assertEqual([r['status'] for r in result], ['PASS', 'FAILED', 'NOT_AVAILABLE', 'NOT_AVAILABLE', 'NOT_AVAILABLE'])
            (root/'sample-license').write_bytes(data + b'changed')
            with self.assertRaises(LabError): audit.acquisitions(root)

    def test_acquisition_paths_cannot_escape_directory(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root/'acquisitions.json').write_text(json.dumps([{'name': '../outside', 'status': 'PASS'}]))
            with self.assertRaises(LabError): audit.acquisitions(root)

    def test_source_pin_and_modified_checkout_fail_before_classification(self):
        with patch.object(audit, 'run', return_value='f'*40):
            with self.assertRaisesRegex(LabError, 'immutable commit'): audit.source_audit('.', '.')
        with patch.object(audit, 'run', side_effect=[audit.COMMUNITY_COMMIT, ' M rocm/rocm.Dockerfile']):
            with self.assertRaisesRegex(LabError, 'tracked community'): audit.source_audit('.', '.')

    def test_origin_claims_require_acquired_matching_commit_responses(self):
        self.assertEqual(audit.fork_origins('.', [])['status'], 'NOT_AVAILABLE')
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            rows = [{'name': name, 'status': 'PASS'} for name in ('triton-branch', 'vllm-commit', 'fa-commit')]
            (root/'triton-branch').write_text(json.dumps({'sha': 'f'*40}))
            with self.assertRaisesRegex(LabError, 'source snapshot'): audit.fork_origins(root, rows)


class CompilerEvidence(unittest.TestCase):
    def test_count_only_entry_kernel_and_preserve_resource_limits(self):
        assembly = '''mxfp4_table:
 v_perm_b32 v0, v1, v2, v3
.Lfunc_end0:
; codeLenInByte = 184
; NumVgprs: 8
; ScratchSize: 0
 .protected helper
helper:
 v_perm_b32 v0, v1, v2, v3
 v_mfma_f32_16x16x4f32 v0, v1, v2, v3
; codeLenInByte = 999
'''
        result = audit.assembly_metrics(assembly, 'mxfp4_table')
        self.assertEqual(result, {'code_bytes': 184, 'vgprs': 8, 'scratch_bytes_per_workitem': 0,
                                  'v_perm_b32': 1, 'forbidden_matrix_instructions': 0})
        with self.assertRaisesRegex(LabError, 'entry kernel missing'):
            audit.assembly_metrics(assembly, 'unknown')
        with self.assertRaisesRegex(LabError, 'scratch_bytes'):
            audit.assembly_metrics(assembly.replace('; ScratchSize: 0', ''), 'mxfp4_table')

    @unittest.skipUnless(shutil.which('c++'), 'CPU C++ compiler unavailable')
    def test_actual_shared_primitive_exhaustive_nibble_equivalence(self):
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp)/'verify'
            subprocess.run([shutil.which('c++'), '-std=c++17', '-O2',
                            str(audit.ROOT/'kernels/mxfp4_unpack_verify.cpp'), '-o', str(output)],
                           check=True, capture_output=True, timeout=30)
            result = subprocess.run([str(output)], check=True, capture_output=True, text=True, timeout=10)
            receipt = json.loads(result.stdout)
            self.assertEqual(receipt['exhaustive_four_nibble_patterns'], 65536)
            self.assertEqual(receipt['packed_checks'], 327680)
            self.assertEqual(receipt['signed_int8_products'], 4096)
            self.assertEqual(receipt['hardware_execution'], 'NOT_RUN')


if __name__ == '__main__':
    unittest.main()
