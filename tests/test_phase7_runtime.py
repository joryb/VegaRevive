import os
import unittest
from copy import deepcopy
from unittest.mock import patch
from compute.runtime import matrix, select


def devices(count):
    result= {'devices':[{'identity':{'bdf':f'0000:{i+1:02x}:00.0','vendor':'0x1002','device':'0x6860','driver':'amdgpu'},
                        'fingerprint':str(i)*64,'telemetry':{'mem_info_vram_total':str(16*1024**3),'mem_info_vram_used':str(i*1024**3),
                        'current_link_width':str([16,8,4][i%3]),'numa_node':'0'}} for i in range(count)]}
    for row in result['devices']:
        row['access']={'scope':'synthetic_fixture','bdf':row['identity']['bdf'],'identity':row['identity'].copy(),'status':'ACCESSIBLE','render':{'status':'PASS'},'kfd':{'status':'PASS'}}
    return result

class RuntimeManager(unittest.TestCase):
    def test_one_through_eight_independent_allocations(self):
        for count in (1,2,3,4,6,8):
            report=matrix(devices(count),{'hip':'libamdhip64.so'},system='Linux',kfd=True,render=True)
            self.assertEqual(len(report['devices']),count)
            self.assertEqual(report['aggregate_vram_bytes'],count*16*1024**3)
            self.assertFalse(report['unified_vram'])
            self.assertTrue(all(d['architecture_evidence']=='PCI_ID_INFERENCE' for d in report['devices']))

    def test_production_refuses_self_claimed_qualification(self):
        report=matrix(devices(1),{'hip':'found'},system='Linux',kfd=True,render=True)
        report['devices'][0]['runtimes'][0]['production_eligible']=True
        self.assertEqual(select(report,'hip')['status'],'BLOCKED')
        self.assertEqual(select(report,'hip',experimental=True)['runtime'],'hip')
        report['scope']='synthetic'
        self.assertEqual(select(report,'hip',experimental=True)['status'],'BLOCKED')

    def test_explicit_cpu_fallback_and_invalid_selection(self):
        report=matrix(devices(1),{},system='Linux')
        self.assertEqual(select(report)['status'],'BLOCKED')
        self.assertEqual(select(report,allow_cpu=True)['runtime'],'cpu')
        self.assertEqual(select(report,'hip',allow_cpu=True)['status'],'BLOCKED')
        for address in ('0000:02:00.0','bad'):
            with self.assertRaises(ValueError):select(report,bdf=address,allow_cpu=True)
        with self.assertRaises(ValueError):select(report,bdf='0000:01:00.0',exclude=['0000:01:00.0'])
        with patch.dict(os.environ,{'HSA_OVERRIDE_GFX_VERSION':'11.0.0'}):
            with self.assertRaises(ValueError):select(report,allow_cpu=True)

    def test_missing_permissions_memory_and_ambiguous_identity(self):
        observation=devices(1);observation['devices'][0]['telemetry']['mem_info_vram_used']='invalid'
        report=matrix(observation,{'hip':'found'},system='Linux',render=True,kfd=False,accessibility={observation['devices'][0]['identity']['bdf']:{**observation['devices'][0]['access'],'kfd':{'status':'BLOCKED'}}})
        self.assertIsNone(report['devices'][0]['vram_free_bytes'])
        self.assertEqual(select(report,'hip',experimental=True)['status'],'BLOCKED')
        observation['devices'].append(deepcopy(observation['devices'][0]))
        with self.assertRaises(ValueError):matrix(observation,{})

class MultiDevicePlanning(unittest.TestCase):
    def test_eight_cards_topology_and_explicit_exclusion(self):
        from validation.topology import choose
        cards=[{'bdf':f'0000:{i+1:02x}:00.0','fingerprint':str(i),'free_vram_bytes':16*1024**3,
                'link_width':[16,8,4][i%3],'root':'r0','numa_node':i%2} for i in range(8)]
        job={'gpus':8,'per_gpu_bytes':[1024]*8,'host_free_bytes':32*1024**3,'host_staging_bytes':1024,
             'minimum_link_width':4,'data_path':'host-mediated'}
        result=choose(cards,job);self.assertEqual(result['status'],'PLANNED');self.assertEqual(len(result['assignment']),8)
        job['exclude']=[cards[0]['bdf']]
        self.assertEqual(choose(cards,job)['status'],'BLOCKED')
        job['gpus']=6;job['per_gpu_bytes']=[1024]*6
        self.assertEqual(choose(cards,job)['status'],'PLANNED')
        with self.assertRaises(ValueError):choose(cards+[cards[0]],job)
        job['data_path']='p2p';self.assertEqual(choose(cards,job)['status'],'BLOCKED')

class WindowsRuntimeManager(unittest.TestCase):
    def test_luid_binding_and_software_fallback_are_explicit(self):
        from compute.runtime import windows_matrix
        from test_phase6_windows import adapter
        inventory={'schema':1,'status':'PASS','scope':'dxgi_read_only_inventory','hardware_certification':'NOT_RUN','adapters':[adapter()]}
        report=windows_matrix(inventory,{'directml':'configured'},scope='live_read_only')
        self.assertEqual(select(report,'directml',luid=adapter()['luid'],experimental=True)['luid'],adapter()['luid'])
        self.assertEqual(select(report,'directml',luid=adapter()['luid'])['status'],'BLOCKED')
        with self.assertRaises(ValueError):select(report,luid='00000000:00000000',allow_cpu=True)
        inventory['adapters'][0]['software_adapter']=True
        self.assertEqual(select(windows_matrix(inventory,{'directml':'configured'},scope='live_read_only'),'directml',experimental=True)['status'],'BLOCKED')
