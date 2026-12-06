"""Synthetic composition plans do not create ROMs or certify hardware."""
from copy import deepcopy
from hashlib import sha256
from importlib import import_module
import unittest
from unittest.mock import patch

from firmware.features import matrix,plan,FEATURES
from firmware.parser import analyze_rom,RomError

fixture=import_module('test_phase3_firmware')


def specification(raw,branch='stock',features=None):
    return {'schema_version':1,'branch':branch,'board':'synthetic D05133 research only','source_sha256':sha256(raw).hexdigest(),
            'features':features or ['core_clock'],'module_donors':{}}


class FeatureDependencies(unittest.TestCase):
    def test_all_branches_features_and_smu_ids_are_source_only(self):
        result=matrix()
        self.assertEqual(set(result['branches']),{'stock','pro','hybrid','universal'})
        self.assertEqual(len(result['features']),11);self.assertIsNone(result['production_foundation'])
        self.assertFalse(result['firmware_mutation_enabled'])
        core=next(r for r in result['features'] if r['feature']=='core_clock')
        self.assertEqual([(m['name'],m['id']) for m in core['linux_reference_smu_commands']],
                         [('SetSoftMinGfxclkByIndex',33),('SetSoftMaxGfxclkByIndex',34)])
        self.assertTrue(all(m['mailbox_writes_required'] and m['physical_execution']=='DISABLED' for r in result['features'] for m in r['linux_reference_smu_commands']))
        self.assertTrue(all(r['physical_validation']=='NOT_RUN' for r in result['features']))

    def test_dependency_closure_existing_solver_and_unknown_bytes_preserved(self):
        raw=fixture.synthetic_rom();before=bytes(raw);spec=specification(raw)
        first=plan(raw,spec);second=plan(raw,spec)
        self.assertEqual(first,second);self.assertEqual(raw,before)
        self.assertEqual(first['composition']['mode'],'analysis_only')
        self.assertIn('powerplay',first['composition']['module_order'])
        self.assertEqual(first['construction_status'],'DISABLED_PHASE9');self.assertFalse(first['flashable'])
        self.assertFalse(first['hardware_qualified']);self.assertIsNone(first['production_foundation'])
        self.assertTrue(first['dependencies']['unresolved'])
        self.assertEqual(first['minimum_proven_modifications'],[])
        self.assertTrue(any(r['classification']=='UNKNOWN' for r in first['dependencies']['fields']))

    def test_each_branch_enforces_existing_identity_policy(self):
        raw=fixture.synthetic_rom()
        for branch in ('stock','hybrid','universal'):
            self.assertFalse(plan(raw,specification(raw,branch))['flashable'])
        with self.assertRaises(RomError):plan(raw,specification(raw,'pro'))
        raw[0x26]=0x61;fixture.checksum(raw)
        self.assertFalse(plan(raw,specification(raw,'pro'))['flashable'])

    def test_unsupported_structure_revisions_and_display_routing_stay_unresolved(self):
        raw=fixture.synthetic_rom();raw[fixture.PP+3]=99;fixture.checksum(raw)
        result=plan(raw,specification(raw))
        self.assertTrue(any(r['structure']=='powerplayinfo' and r['revision']==[8,99] for r in result['unresolved_structures']))
        core=next(r for r in result['features'] if r['feature']=='core_clock')
        self.assertEqual(next(t for t in core['structures'] if t['name']=='powerplayinfo')['confidence'],'UNKNOWN')
        display=next(r for r in matrix()['features'] if r['feature']=='mini_displayport')
        self.assertIn('board-specific connector electrical routing UNKNOWN',display['hardware_dependencies'])
        self.assertEqual(display['qualification'],'BLOCKED')

    def test_stale_source_unknown_features_donors_and_authorization_claims_rejected(self):
        raw=fixture.synthetic_rom()
        for change in ({'source_sha256':'0'*64},{'features':['invented']},{'hardware_qualified':True},
                       {'module_donors':{'core_clock':'absent'}},{'module_donors':{'unknown_module':'base'}}):
            with self.assertRaises(RomError):plan(raw,{**specification(raw),**change})
        with self.assertRaises(RomError):plan(raw,specification(raw),{'base':raw})
        for change in ({'schema_version':True},{'features':[{}]},{'branch':False},{'module_donors':{'core_clock':[]}}):
            with self.assertRaises(RomError):plan(raw,{**specification(raw),**change})
        with self.assertRaises(RomError):plan(raw,specification(raw),[])

    def test_incompatible_donor_revision_is_not_a_table_transplant(self):
        raw=fixture.synthetic_rom();donor=deepcopy(raw);donor[fixture.PP+3]=99;fixture.checksum(donor)
        spec=specification(raw);spec['module_donors']={'powerplay':'other'}
        result=plan(raw,spec,{'other':donor})
        self.assertTrue(any(r.get('reason')=='table revisions differ' for r in result['dependencies']['incompatibilities']))
        self.assertEqual(result['status'],'BLOCKED');self.assertFalse(result['firmware_mutation_enabled'])


if __name__=='__main__':unittest.main()
