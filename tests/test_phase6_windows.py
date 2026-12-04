"""Windows report contracts use synthetic JSON; native API execution belongs to Windows CI."""
from copy import deepcopy
import unittest
from windows.compute.report import validate


def adapter():
    return {'name': 'SYNTHETIC MI25', 'luid': '00000000:00000123', 'software_adapter': False,
            'vendor_id': 0x1002, 'device_id': 0x6860, 'subsystem_id': 1, 'revision': 0,
            'dedicated_vram_bytes': 16*1024**3, 'dedicated_system_bytes': 0, 'shared_system_bytes': 8*1024**3,
            'local_memory': None, 'nonlocal_memory': None}


def result(backend='d3d12'):
    return {'schema': 1, 'status': 'PASS', 'backend': backend, 'scope': 'physical_gpu',
            'evidence_class': 'GPU_NUMERICAL_PASS', 'hardware_certification': 'NOT_RUN', 'cpu_fallback': False,
            'checked_elements_per_dispatch': 64, 'warmup_dispatches': 1, 'precision': 'FP32',
            'timing_scope': 'host_dispatch_copy_readback_wait', 'repeated_ms': [1.0,1.2,0.9], 'adapter': adapter()}


class WindowsCollectorContracts(unittest.TestCase):
    def test_valid_hardware_structure_is_not_physical_qualification(self):
        for backend in ('d3d12','directml'):
            report = validate(result(backend), backend, luid='00000000:00000123')
            self.assertEqual(report['scope'], 'imported_report_structure')
            self.assertEqual(report['evidence_class'], 'STATIC_VERIFIED')
            self.assertEqual(report['hardware_certification'], 'NOT_RUN')

    def test_wrong_device_software_fallback_and_qualification_are_rejected(self):
        for field, value in [('vendor_id',0x10de),('device_id',0x687f),('software_adapter',True),
                             ('luid','00000000:00000456')]:
            document=result(); document['adapter'][field]=value
            with self.assertRaises(ValueError): validate(document,'d3d12',luid='00000000:00000123')
        for field,value in [('cpu_fallback',True),('cpu_fallback','false'),('hardware_certification','PASS'),
                            ('evidence_class','CPU_NUMERICAL_PASS'),('precision','BF16')]:
            document=result();document[field]=value
            with self.assertRaises(ValueError):validate(document,'d3d12',luid='00000000:00000123')

    def test_bad_or_ambiguous_selection_fails(self):
        for kwargs in ({},{'luid':'bad'},{'luid':'00000000:00000123','software_fixture':True}):
            with self.assertRaises(ValueError):validate(result(),'d3d12',**kwargs)
        document={'schema':1,'status':'PASS','scope':'dxgi_read_only_inventory','hardware_certification':'NOT_RUN',
                  'adapters':[adapter(),adapter()]}
        with self.assertRaisesRegex(ValueError,'Ambiguous'):validate(document,'inventory')

    def test_timing_and_output_coverage_are_strict(self):
        for value in (float('nan'),float('inf'),10**1000,-1,0,True,'1'):
            document=result();document['repeated_ms'][0]=value
            with self.assertRaises(ValueError):validate(document,'d3d12',luid='00000000:00000123')
        for field,value in [('checked_elements_per_dispatch',63),('checked_elements_per_dispatch',64.0),('warmup_dispatches',0),('timing_scope','GPU-only'),
                            ('repeated_ms',[1.0]),('backend','cuda')]:
            document=result();document[field]=value
            with self.assertRaises(ValueError):validate(document,'d3d12',luid='00000000:00000123')

    def test_explicit_software_fixture_remains_cpu_evidence(self):
        document=result('directml');document.update(scope='software_fixture',evidence_class='CPU_NUMERICAL_PASS',cpu_fallback=True)
        document['adapter']['software_adapter']=True
        report=validate(document,'directml',software_fixture=True)
        self.assertEqual(report['original_scope'],'software_fixture')
        with self.assertRaises(ValueError):validate(document,'directml',luid='00000000:00000123')

    def test_vram_budgets_binary_digest_and_failure_contract(self):
        document=result();document['adapter']['dedicated_vram_bytes']=-1
        with self.assertRaises(ValueError):validate(document,'d3d12',luid='00000000:00000123')
        with self.assertRaises(ValueError):validate(result(),'d3d12',luid='00000000:00000123',binary_sha256='a'*64)
        for status in ('FAIL','BLOCKED'):
            failure={'status':status,'error':'fixture unavailable','hardware_certification':'NOT_RUN'}
            self.assertEqual(validate(failure,'d3d12')['status'],status)
