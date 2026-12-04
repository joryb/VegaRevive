from copy import deepcopy
import unittest
from validation.commission import stages_for,STAGES
from validation.stock import numerical_result

class Commissioning(unittest.TestCase):
    def state(self):
        return {'board':'MI25-A','serial':'physical-unverified-fixture','passed':{source:{'status':'PASS','scope':'synthetic_fixture'} for _,_,source,_ in STAGES if source}}
    def test_dependency_failure_blocks_later_self_claims(self):
        state=self.state();state['passed']['backup']['status']='FAIL'
        rows={r['stage']:r for r in stages_for(state,scope='synthetic')['stages']}
        self.assertEqual(rows['original_backup']['status'],'FAIL')
        self.assertEqual(rows['torch']['status'],'BLOCKED')
        self.assertEqual(rows['single_inference']['status'],'BLOCKED')
    def test_missing_live_identity_and_missing_stage_never_qualify(self):
        result=stages_for(self.state(),live=False,scope='synthetic')
        self.assertEqual(result['physical_certification'],'NOT_RUN')
        self.assertEqual(next(r['status'] for r in result['stages'] if r['stage']=='pcie_bar'),'BLOCKED')
        state=self.state();state['passed'].pop('vram')
        self.assertEqual(next(r['status'] for r in stages_for(state)['stages'] if r['stage']=='native_hip'),'BLOCKED')
    def test_vram_results_bind_coverage_device_and_counts(self):
        v={'status':'PASS','scope':'GPU_NUMERICAL_PASS','architecture':'gfx900','bdf':'0000:03:00.0','allocated_bytes':67108864,
           'patterns':6,'checked_words':67108864//4*6,'coverage':'allocated_buffer_only','full_hbm_integrity':'NOT_TESTED'}
        report={'status':'PASS','cleanup':{'status':'PASS'},'exit_code':0,'result':v}
        self.assertTrue(numerical_result('vram',report,'0000:03:00.0'))
        for key,value in [('bdf','0000:04:00.0'),('checked_words',1),('scope','synthetic'),('full_hbm_integrity','PASS')]:
            bad=deepcopy(report);bad['result'][key]=value
            self.assertFalse(numerical_result('vram',bad,'0000:03:00.0'))
