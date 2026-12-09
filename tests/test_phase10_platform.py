"""Synthetic admission/placement regressions; no physical GPU result is claimed."""
from copy import deepcopy
from hashlib import sha256
import json
import io
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from control.electrical import ElectricalBudget, EXPERIMENT_WATTS, preview
from control.engine import Queue, validate
from control import reservations
from control.sysfs import ControlError
from compute.placement import plan as place_components
from tests.test_phase8_compute import devices, component
from validation.commission import stages_for, report as commissioning_report
from validation.platform import REQUIRED, readiness, prepare_benchmarks, PROTOCOL
from validation.topology import choose, main as topology_main


def fixture():
    cards = devices(3);states = [];envelopes = []
    for i, d in enumerate(cards):
        d.update(bdf=d['identity']['bdf'],link_width=(16,16,8)[i],total_vram_bytes=16*1024**3)
        board = 'MI25-'+'ABC'[i]
        thermal = {'board': board,'fingerprint':d['fingerprint'],'temperatures_mC':{'temp1_input':65000},
                   'power_max_uW':250_000_000,'minimum_rpm':1800,'maximum_age_s':1,'evidence':'synthetic thermal review only'}
        canonical = sha256(json.dumps(thermal,sort_keys=True,separators=(',',':')).encode()).hexdigest()
        raw_hash = sha256(json.dumps(thermal,indent=2).encode()).hexdigest()
        states.append({'board':board,'serial':'synthetic-'+str(i),'passed':{key:{'file':'fixture','sha256':'0'*64} for key in ('board','power_cooling','backup','pci','driver',*REQUIRED)},
                       'binding':{'bdf':d['bdf'],'fingerprint':d['fingerprint']},
                       'monitoring_policy':{'document':thermal,'sha256':raw_hash,'document_sha256':canonical,'tach':'/sys/class/hwmon/hwmon99/fan1_input'}})
        envelopes.append({'board':board,'bdf':d['bdf'],'fingerprint':d['fingerprint'],
                          'board_budget_uW':300_000_000,'monitoring_policy_sha256':raw_hash})
    policy = {'schema':1,'accounting_basis':'DC_output_reservation','host_budget_uW':1_200_000_000,
              'host_reserve_uW':250_000_000,'cards':envelopes,
              'review':{'proposed_by':'synthetic proposer','reviewed_by':'synthetic independent reviewer','evidence':'SYNTHETIC_FIXTURE, no physical approval'}}
    return cards, states, policy


def job():
    return {'gpus':3,'per_gpu_bytes':[12*1024**3,12*1024**3,8*1024**3],'host_free_bytes':32*1024**3,
            'host_staging_bytes':1024**3,'minimum_link_width':8,'data_path':'host-mediated'}


class ElectricalReservations(unittest.TestCase):
    def test_all_research_targets_stay_unapproved_and_do_not_fill_policy(self):
        for watts in EXPERIMENT_WATTS:
            p = preview([watts]*3,250,1000)
            self.assertEqual(p['reserved_total_watts'],3*watts+250)
            self.assertEqual(p['status'],'PREVIEW_ONLY');self.assertFalse(p['runtime_write_authority'])
            self.assertIsNone(p['measured_host_watts'])
        with self.assertRaises(ValueError):preview([True]*3,250,1000)
        template = json.loads((PROTOCOL.parent/'platform-electrical-policy.template.json').read_text())
        with self.assertRaises(ControlError):ElectricalBudget(template)

    def test_fleet_reservation_keeps_idle_cards_and_independent_jobs_in_budget(self):
        cards, states, policy = fixture();budget = ElectricalBudget(policy)
        budget.bind_monitoring(states)
        for _independent_job in range(3):
            result = budget.assess(cards)
            self.assertEqual(result['reserved_total_watts'],1150)
            self.assertEqual(result['headroom_watts'],50)
            with self.assertRaises(ControlError):budget.assess(cards[:1])
        policy['host_budget_uW'] = 1_000_000_000
        self.assertEqual(ElectricalBudget(policy).assess(cards)['status'],'BLOCKED')

    def test_independent_review_and_every_identity_are_required(self):
        cards, states, policy = fixture()
        for key,value in [('reviewed_by','  SYNTHETIC PROPOSER '),('evidence','')]:
            bad=deepcopy(policy);bad['review'][key]=value
            with self.assertRaises(ControlError):ElectricalBudget(bad)
        for key in ('bdf','fingerprint','board'):
            bad=deepcopy(policy);bad['cards'][1][key]=bad['cards'][0][key]
            with self.assertRaises(ControlError):ElectricalBudget(bad)
        cards[2]['fingerprint']='f'*64
        with self.assertRaises(ControlError):ElectricalBudget(policy).assess(cards)
        labeled=deepcopy(policy);labeled['status']='VERIFIED'
        with self.assertRaises(ControlError):ElectricalBudget(labeled)

    def test_review_binds_exact_stock_thermal_document_and_no_sensor_is_synthesized(self):
        cards, states, policy = fixture();budget=ElectricalBudget(policy)
        for field in ('power_max_uW','minimum_rpm'):
            changed=deepcopy(states);changed[0]['monitoring_policy']['document'][field]+=1
            with self.assertRaises(ControlError):budget.bind_monitoring(changed)
        changed=deepcopy(states);changed[1]['monitoring_policy']['sha256']='f'*64
        with self.assertRaises(ControlError):budget.bind_monitoring(changed)
        result=budget.assess(cards)
        self.assertIsNone(result['measured_host_watts'])
        self.assertIn('ASIC',result['sensor_interpretation'])


class ThreeCardPlacement(unittest.TestCase):
    def test_asymmetric_three_card_placement_retains_individual_allocations(self):
        cards, states, policy=fixture()
        result=choose(cards,{**job(),'electrical_budget':policy})
        self.assertEqual(result['status'],'PLANNED');self.assertEqual(len(result['assignment']),3)
        self.assertEqual(result['electrical']['reserved_total_watts'],1150)
        self.assertEqual(len(result['link_relations']),3)
        result=place_components(cards,[component(str(i)) for i in range(3)],host_free_bytes=32*1024**3,
                                host_staging_bytes=1024**3,electrical_budget=policy)
        self.assertEqual(result['status'],'PASS');self.assertFalse(result['unified_memory'])
        self.assertEqual(len({a['bdf'] for a in result['assignments']}),3)
        oversized=job();oversized['per_gpu_bytes'][0]=20*1024**3
        self.assertEqual(choose(cards,oversized)['status'],'BLOCKED')

    def test_electrical_overcommit_blocks_both_existing_planners(self):
        cards, states, policy=fixture();policy['host_budget_uW']=1_000_000_000
        self.assertEqual(choose(cards,{**job(),'electrical_budget':policy})['status'],'BLOCKED')
        result=place_components(cards,[component('one')],host_free_bytes=32*1024**3,host_staging_bytes=1024**3,electrical_budget=policy)
        self.assertEqual(result['status'],'BLOCKED');self.assertEqual(result['assignments'],[])

    def test_exclusion_cannot_hide_idle_card_electrical_consumption(self):
        cards, states, policy=fixture();j=job();j.update(gpus=1,per_gpu_bytes=[1024],exclude=[cards[2]['bdf']])
        result=choose(cards,{**j,'electrical_budget':policy})
        self.assertEqual(result['status'],'PLANNED');self.assertEqual(result['electrical']['reserved_total_watts'],1150)

    def test_failed_card_isolated_in_report_and_blocks_three_card_dispatch(self):
        cards,states,policy=fixture()
        result=readiness(states,cards,policy,job=job())
        self.assertEqual(result['status'],'PREREQUISITES_PRESENT');self.assertFalse(result['unified_vram'])
        self.assertEqual(result['gpu_execution'],'NOT_RUN')
        states[1]['passed'].pop('vram')
        result=readiness(states,cards,policy,live_errors={cards[1]['bdf']:'synthetic driver fault'},job=job())
        self.assertEqual([c['status'] for c in result['cards']],['PREREQUISITES_PRESENT','BLOCKED','PREREQUISITES_PRESENT'])
        self.assertEqual(result['placement']['status'],'BLOCKED')
        self.assertIn('vram',result['cards'][1]['reasons'][0])

    def test_missing_thermal_sensor_policy_and_narrowed_link_remain_blocked(self):
        cards,states,policy=fixture();states[0]['monitoring_policy']['document']['temperatures_mC']={}
        self.assertEqual(readiness(states,cards,policy)['cards'][0]['status'],'BLOCKED')
        cards,states,policy=fixture();cards[2]['link_width']=4
        result=readiness(states,cards,policy)
        self.assertEqual(result['topology_status'],'OBSERVED_TARGET')
        self.assertTrue(result['topology_warnings'])

    def test_topology_cli_reports_invalid_review_as_an_admission_error(self):
        cards,_,policy=fixture();policy['review']['reviewed_by']=policy['review']['proposed_by']
        with tempfile.TemporaryDirectory() as base:
            manifest=Path(base)/'job.json';manifest.write_text(json.dumps({**job(),'electrical_budget':policy}))
            with patch('validation.topology.discover',return_value=cards), patch.object(sys,'argv',['topology','--job',str(manifest)]), \
                 patch('sys.stderr',new_callable=io.StringIO) as stderr, self.assertRaises(SystemExit) as error:
                topology_main()
            self.assertEqual(error.exception.code,2)
            self.assertIn('independent reviewer',stderr.getvalue());self.assertNotIn('Traceback',stderr.getvalue())


class ExistingQueueIntegration(unittest.TestCase):
    def test_physical_admission_covers_idle_fleet_before_independent_jobs(self):
        cards,states,policy=fixture()
        # Only hardware acquisition is replaced. Real queue admission, policy
        # parser, complete-fleet arithmetic and thermal-policy binding execute.
        class Selected:
            def __init__(self,state):self.state=state;self.path=Path(state['binding']['bdf'])
            def fingerprint(self):return self.state['binding']['fingerprint']
        with tempfile.TemporaryDirectory() as base:
            base=Path(base);policy_path=base/'electrical.json';policy_path.write_text(json.dumps(policy))
            # Keep the real caller UID: patching the shared os module changes
            # stock.private_directory too and falsely rejects CI-owned files.
            with patch('control.engine.inventory',return_value={'devices':cards}), \
                 patch('control.engine.stock.load',side_effect=lambda p:states[int(p.name)]), \
                 patch('control.engine.stock.selected_device',side_effect=Selected), patch('control.engine.SysfsSampler'):
                q=Queue(base/'queue',boards=[base/str(i) for i in range(3)],electrical_policy=policy_path)
                for i in range(3):
                    spec={'kind':'hip-transfers','devices':[{'hip_index':i,'bdf':cards[i]['bdf']}]}
                    self.assertEqual(len(q.cards(spec)[0]),1)
                policy['host_budget_uW']=1_000_000_000;policy_path.write_text(json.dumps(policy))
                with self.assertRaisesRegex(ControlError,'exceed'):q.cards(spec)
                policy['host_budget_uW']=1_200_000_000;policy['cards'][2]['fingerprint']='f'*64;policy_path.write_text(json.dumps(policy))
                with self.assertRaisesRegex(ControlError,'complete installed'):q.cards(spec)
                q.electrical_policy=None
                with self.assertRaisesRegex(ControlError,'three-card'):q.cards(spec)

    def test_one_cleanup_failure_quarantines_only_its_card_in_existing_queue(self):
        cards,_,_=fixture()
        with tempfile.TemporaryDirectory() as base:
            q=Queue(Path(base)/'queue',simulation=True)
            for i in range(3):
                spec={'id':'card'+str(i),'kind':'hip-transfers','devices':[{'hip_index':i,'bdf':cards[i]['bdf']}],
                      'bytes':4096,'repeats':3,'memory_bytes':1024**2}
                if i==1:spec['fixture_fault']='cleanup'
                q.submit(spec)
            result=q.run(concurrency=3)
            self.assertEqual([result['jobs']['card'+str(i)]['status'] for i in range(3)],['PASS','FAIL','PASS'])
            retained=[row['bdf'] for rows in reservations.load(q.reserved).values() for row in rows]
            self.assertEqual(retained,[cards[1]['bdf']])

    def test_commissioning_historical_pass_cannot_hide_stale_live_binding(self):
        cards,states,_=fixture()
        self.assertTrue(stages_for(states[0],live=False)['stock_baseline_complete'])
        self.assertFalse(stages_for(states[0],live=False)['live_stock_baseline_complete'])
        with patch('validation.commission.stock.load',return_value=states[0]), \
             patch('validation.commission.stock.selected_device',side_effect=ControlError('stale boot')), \
             patch('validation.commission.topology',return_value=[]),patch('validation.commission.runtimes',return_value={}), \
             patch('validation.commission.host_identity',return_value={}):
            result=commissioning_report([Path('synthetic')])
        self.assertEqual(result['status'],'BLOCKED');self.assertEqual(result['boards'][0]['live_identity_error'],'stale boot')


class ReproducibleManifests(unittest.TestCase):
    def test_preparation_generates_valid_exact_identity_manifests_without_executing(self):
        cards,_,_=fixture()
        with tempfile.TemporaryDirectory() as base:
            base=Path(base);binary=base/'collector';binary.write_text('synthetic artifact, never executed')
            output=base/'prepared'
            result=prepare_benchmarks([(str(i),d['bdf']) for i,d in enumerate(cards)],binary,[base],output,binary)
            self.assertEqual(result['status'],'PREPARED_NOT_RUN');self.assertEqual(len(result['manifests']),8)
            for name in result['manifests']:
                spec=json.loads((output/name).read_text());validate(spec)
                self.assertEqual(spec['sha256'],sha256(binary.read_bytes()).hexdigest())
                self.assertTrue(all(d['bdf'] in {c['bdf'] for c in cards} for d in spec['devices']))
            with self.assertRaises(ValueError):prepare_benchmarks([(str(i),d['bdf']) for i,d in enumerate(cards)],binary,[base],output)

    def test_cli_preview_cannot_claim_measurement_or_hardware_approval(self):
        done=subprocess.run([sys.executable,'-m','validation.platform','power-preview','--host-reserve-watts','250','--host-budget-watts','1000'],
                            capture_output=True,text=True,check=True)
        result=json.loads(done.stdout);self.assertFalse(result['research_targets_approved'])
        self.assertEqual([r['card_watts'][0] for r in result['previews']],list(EXPERIMENT_WATTS))
        self.assertEqual([r['budget_fits'] for r in result['previews']],[True,True,True,True,False])


if __name__=='__main__':unittest.main()
