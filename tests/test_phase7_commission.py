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
        v={'status':'PASS','scope':'GPU_NUMERICAL_PASS','architecture':'gfx900','bdf':'0000:03:00.0','allocated_bytes':14*1024**3,'available_bytes_at_start':15*1024**3,'iterations':1,'mismatches':0,
           'patterns':40,'checked_words':14*1024**3//4*80,'coverage':'allocated_buffer_only','full_hbm_integrity':'NOT_TESTED'}
        report={'status':'PASS','cleanup':{'status':'PASS'},'exit_code':0,'result':v}
        self.assertTrue(numerical_result('vram',report,'0000:03:00.0'))
        for key,value in [('bdf','0000:04:00.0'),('checked_words',1),('scope','synthetic'),('full_hbm_integrity','PASS')]:
            bad=deepcopy(report);bad['result'][key]=value
            self.assertFalse(numerical_result('vram',bad,'0000:03:00.0'))

class SpecializedCollectorEvidence(unittest.TestCase):
    def test_transfer_stage_rejects_unrelated_collectives_and_inference_replays_golden_tokens(self):
        import json
        from pathlib import Path
        lock=json.loads((Path(__file__).resolve().parents[1]/'inference/model-lock.json').read_text())
        value={'status':'PASS','scope':'GPU_NUMERICAL_PASS','backend':'vulkan','device':{'bdf':'0000:03:00.0'},
               'model':{'sha256':lock['model']['sha256']},'hardware_certification':'NOT_RUN',
               'measurements':[{'tokens':lock['expected_tokens']['F32']} for _ in range(3)]}
        outer={'status':'PASS','exit_code':0,'cleanup':{'status':'PASS'},'result':value}
        self.assertTrue(numerical_result('inference',outer,'0000:03:00.0'))
        bad=deepcopy(outer);bad['result']['measurements'][0]['tokens']=[0]*8
        self.assertFalse(numerical_result('inference',bad,'0000:03:00.0'))
        bad=deepcopy(outer);bad['result']['status']='FAIL'
        self.assertFalse(numerical_result('inference',bad,'0000:03:00.0'))
        unrelated={'status':'PASS','architecture':'gfx900','scope':'physical_gpu_execution','hardware_certification':'NOT_RUN',
                   'backend':'RCCL','devices':[{'hip_index':0,'bdf':'0000:03:00.0'}],'measurements':[]}
        outer['result']=unrelated
        self.assertFalse(numerical_result('transfers',outer,'0000:03:00.0'))
