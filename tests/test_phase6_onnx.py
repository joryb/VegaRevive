"""Pure contract tests; direct inference imports are lazy and never simulated as GPU proof."""
import unittest
from windows.compute.onnx_add import profile_provider,select_adapter
from windows.compute.stage_onnx import records
from copy import deepcopy


class OnnxEvidence(unittest.TestCase):
    def test_pinned_dependency_lock_has_exact_artifacts(self):
        rows=records();self.assertGreaterEqual(len(rows),8)
        self.assertEqual(len(rows),len({r['name'] for r in rows}))
        self.assertTrue(all(len(r['sha256'])==64 for r in rows))

    def test_only_actual_provider_events_are_admitted(self):
        event={'cat':'Node','name':'Add_kernel_time','dur':3,'args':{'provider':'DmlExecutionProvider','op_name':'Add'}}
        self.assertEqual(len(profile_provider([event],'DmlExecutionProvider')),1)
        for provider in ('CPUExecutionProvider',None):
            bad=deepcopy(event);bad['args']['provider']=provider
            with self.assertRaises(ValueError):profile_provider([bad],'DmlExecutionProvider')
        with self.assertRaises(ValueError):profile_provider([],'DmlExecutionProvider')
        bad=deepcopy(event);bad['dur']=float('nan')
        with self.assertRaises(ValueError):profile_provider([bad],'DmlExecutionProvider')

    def test_no_default_or_ambiguous_gpu_selection(self):
        # Complete DXGI metadata fixture, explicitly synthetic here.
        from test_phase6_windows import adapter
        report={"schema":1,"status":"PASS","scope":"dxgi_read_only_inventory",
                "hardware_certification":"NOT_RUN","adapters":[adapter()]}
        for row in report['adapters']:row['ort_adapter_index']=0
        luid=report['adapters'][0]['luid']
        self.assertEqual(select_adapter(report,luid)['ort_adapter_index'],0)
        bad=deepcopy(report);bad['adapters']*=2
        with self.assertRaises(ValueError):select_adapter(bad,luid)
        bad=deepcopy(report);bad['adapters'][0]['software_adapter']=True
        with self.assertRaises(ValueError):select_adapter(bad,luid)
