"""Correct aperture distinctions and allocated-buffer qualification contracts."""
from copy import deepcopy
import unittest
from firmware.variants import candidate_policy
from validation.hardware import aperture,pass_h01
from validation.platform import readiness
from validation.stock import numerical_result
from test_phase10_platform import fixture

class HardwareCorrections(unittest.TestCase):
    def test_small_bar_is_reported_but_not_assumed_to_break_all_compute(self):
        report={'identity':{'device':'0x6860'},'fingerprint':'a'*64,
                'resources':[{'start':0x100000000,'bytes':256*1024**2,'flags':0x200}],
                'telemetry':{'mem_info_vram_total':str(16*1024**3),'mem_info_vis_vram_total':str(256*1024**2)}}
        self.assertTrue(pass_h01(report))
        self.assertFalse(aperture(report)['full_visible_aperture'])
        self.assertEqual(aperture(report)['allocation_correctness'],'NOT_RUN')
        bad=deepcopy(report);bad['telemetry']['mem_info_vram_total']='-1'
        self.assertIsNone(aperture(bad)['full_visible_aperture'])
        bad=deepcopy(report);bad['telemetry']['mem_info_vis_vram_total']=str(32*1024**3)
        self.assertIsNone(aperture(bad)['full_visible_aperture'])
        report['resources'].insert(0,{'start':0,'bytes':0,'flags':0})
        self.assertFalse(pass_h01(report))

    def test_one_two_three_cards_and_asymmetric_links_require_independent_records(self):
        for n in (1,2,3):
            cards,states,policy=fixture();cards=cards[:n];states=states[:n];policy['cards']=policy['cards'][:n]
            cards[-1]['link_width']=4
            r=readiness(states,cards,policy)
            self.assertEqual(r['status'],'PREREQUISITES_PRESENT')
            self.assertEqual(r['target']['cards'],n)
            self.assertFalse(r['unified_vram']);self.assertTrue(r['topology_warnings'])
            cards[-1]['link_width']=None
            self.assertEqual(readiness(states,cards,policy)['status'],'BLOCKED')

    def test_tiny_old_vram_result_cannot_qualify_a_card(self):
        v={'status':'PASS','scope':'GPU_NUMERICAL_PASS','architecture':'gfx900','bdf':'0000:03:00.0',
           'allocated_bytes':14*1024**3,'available_bytes_at_start':15*1024**3,'iterations':1,'mismatches':0,
           'patterns':40,'checked_words':14*1024**3//4*80,'coverage':'allocated_buffer_only','full_hbm_integrity':'NOT_TESTED'}
        r={'status':'PASS','cleanup':{'status':'PASS'},'exit_code':0,'result':v}
        self.assertTrue(numerical_result('vram',r,v['bdf']))
        for field,value in [('allocated_bytes',64*1024**2),('mismatches',1),('checked_words',1),('iterations',0),('available_bytes_at_start',True)]:
            bad=deepcopy(r);bad['result'][field]=value
            self.assertFalse(numerical_result('vram',bad,v['bdf']))

    def test_hp_candidate_quarantine_is_digest_bound_and_never_authorizes_flash(self):
        p=candidate_policy('f349ff60f39c98c62a6f89842bb9ca29231174b1a840f1af16811e89da831779')
        self.assertEqual(p['status'],'QUARANTINED');self.assertFalse(p['flash_authorized'])
        self.assertFalse(candidate_policy('0'*64)['flash_authorized'])
