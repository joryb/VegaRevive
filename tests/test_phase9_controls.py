"""Synthetic observations only. No physical control or mailbox is accessed."""
from copy import deepcopy
from http.client import HTTPConnection
from http.server import ThreadingHTTPServer
import json
from pathlib import Path
import tempfile
import threading
import unittest
from unittest.mock import patch

from control.capabilities import basis,matrix,fleet,preview,load
from control.sysfs import ControlError
from dashboard.hardware import configuration,overview
from dashboard.__main__ import Handler,HTML


def snapshot(index=1):
    text={
        'pp_od_clk_voltage':'OD_SCLK:\n0: 500MHz 800mV\n1: 1000MHz 950mV\n2: 1500MHz 1050mV\n'
                            'OD_MCLK:\n0: 500MHz 800mV\n1: 900MHz 1000mV\n'
                            'OD_RANGE:\nSCLK: 500MHz 1600MHz\nMCLK: 500MHz 1000MHz\nVDDC: 800mV 1150mV',
        'pp_dpm_sclk':'0: 500MHz\n1: 1000MHz *\n2: 1500MHz',
        'pp_dpm_mclk':'0: 500MHz\n1: 900MHz *',
        'pp_dpm_socclk':'0: 500MHz *\n1: 950MHz',
        'power_dpm_force_performance_level':'auto',
        'pp_power_profile_mode':'0 BOOTUP_DEFAULT*: 70 60 0 0\n5 COMPUTE : 30 60 0 6',
    }
    return {'scope':'synthetic_fixture','fingerprint':f'{index:064x}',
            'identity':{'bdf':f'0000:{index:02x}:00.0','vendor':'0x1002','device':'0x6860','driver':'amdgpu','unique_id':str(index),'vbios_version':'fixture'},
            'interfaces':{name:{'present':True,'writable':True,'text':value} for name,value in text.items()},
            'hwmon':{'hwmon3':{'power1_cap':'200000000','power1_cap_min':'150000000','power1_cap_max':'250000000',
                               'power1_input':'170000000','temp1_input':'45000','pwm1':'120','pwm1_enable':'2'}},
            'telemetry':{'gpu_busy_percent':'0'}}


def request(s,control='core_clock_state',parameters=None):
    return {'schema_version':1,'binding':{'bdf':s['identity']['bdf'],'fingerprint':s['fingerprint'],'basis_sha256':basis(s)},
            'requests':[{'control':control,'parameters':parameters if parameters is not None else
                         {'level':1,'clock_MHz':1100,'expected':{'clock_MHz':1000,'voltage_mV':950}}}]}


class CapabilityModel(unittest.TestCase):
    def test_source_support_encoding_limits_are_not_safe_board_limits(self):
        r=matrix(snapshot())
        self.assertEqual(r['controls']['core_clock_state']['driver_exposure'],'EXPOSED')
        self.assertEqual(r['controls']['core_clock_state']['hardware_safe_limits']['status'],'UNKNOWN')
        self.assertEqual(r['controls']['hbm_vddc_state']['units'],'mV requested VDDC')
        self.assertFalse(r['hardware_write_authority'])
        self.assertTrue(all(not v['write_enabled'] for v in r['controls'].values()))
        self.assertFalse(r['controls']['vddci_voltage']['offline_preview_available'])
        self.assertEqual(r['power_targets_status'],'RESEARCH_ONLY_NOT_OPERATING_LIMITS')
        policy=r['linux_overdrive_policy']
        self.assertEqual(policy['overdrive_mask'],0x4000);self.assertEqual(policy['pinned_default_mask']&policy['overdrive_mask'],0)
        self.assertFalse(policy['enabled_in_pinned_default']);self.assertIsNone(policy['current_loaded_mask'])
        self.assertIn('Distinct from SMU9',policy['smu_namespace_relationship'])
        windows=matrix(snapshot(),'Windows')
        self.assertTrue(all(not v['offline_preview_available'] for v in windows['controls'].values()))
        self.assertEqual(windows['controls']['core_clock_state']['source_support'],'UNRESOLVED')
        with self.assertRaises(ControlError):preview(snapshot(),request(snapshot()),'Windows')

    def test_configuration_binding_ignores_measurements_but_catches_changed_settings(self):
        s=snapshot();changed=deepcopy(s)
        changed['hwmon']['hwmon3'].update(temp1_input='80000',power1_input='190000000')
        changed['telemetry']['gpu_busy_percent']='100'
        changed['interfaces']['pp_dpm_sclk']['text']='0: 500MHz *\n1: 1000MHz\n2: 1500MHz'
        self.assertEqual(basis(s),basis(changed))
        changed['hwmon']['hwmon3']['power1_cap']='175000000'
        self.assertNotEqual(basis(s),basis(changed))
        with self.assertRaises(ControlError):preview(changed,request(s))
        with self.assertRaises(ControlError):preview(snapshot(2),request(s))

    def test_absent_malformed_and_non_amd_controls_are_disabled(self):
        for alter,control in [(lambda s:s['interfaces'].pop('pp_od_clk_voltage'),'core_clock_state'),
                              (lambda s:s['interfaces']['pp_dpm_sclk'].update(text='0: 500MHz\n0: 900MHz'),'core_dpm_range'),
                              (lambda s:s['hwmon']['hwmon3'].update(power1_cap='NaN'),'power_cap')]:
            s=snapshot();alter(s);r=matrix(s)
            self.assertFalse(r['controls'][control]['offline_preview_available'])
        s=snapshot();s['identity']['vendor']='0x10de';s['identity']['driver']='nouveau'
        self.assertEqual(matrix(s)['controls']['core_dpm_range']['driver_exposure'],'UNSUPPORTED')
        with self.assertRaises(ControlError):matrix({'hwmon':[]})
        with self.assertRaises(ControlError):fleet({'devices':[{'identity':[]}]})
        with self.assertRaises(ControlError):fleet({'devices':[{'fingerprint':[]}]})
        with self.assertRaises(ControlError):fleet({'devices':[{'identity':{'bdf':[]}}]})
        for alter,control in [(lambda s:s['interfaces']['pp_od_clk_voltage'].update(text=s['interfaces']['pp_od_clk_voltage']['text'].replace('SCLK: 500MHz 1600MHz','SCLK: 500mV 1600mV')),'core_clock_state'),
                              (lambda s:s['interfaces']['pp_dpm_sclk'].update(text='0: 500MHz\nmalformed hidden state'),'core_dpm_range'),
                              (lambda s:s['hwmon']['hwmon3'].update(power1_cap='200500000'),'power_cap'),
                              (lambda s:s['hwmon']['hwmon3'].update(pwm1='300'),'fan_pwm')]:
            s=snapshot();alter(s);self.assertFalse(matrix(s)['controls'][control]['offline_preview_available'])
        for value in ('UNKNOWN','profile_peak'):
            s=snapshot();s['interfaces']['power_dpm_force_performance_level']['text']=value
            r=matrix(s);self.assertEqual(r['controls']['core_clock_state']['driver_exposure'],'EXPOSED')
            self.assertFalse(r['controls']['core_clock_state']['offline_preview_available'])

    def test_clock_voltage_and_power_requests_remain_offline(self):
        s=snapshot();r=preview(s,request(s))
        self.assertEqual(r['status'],'PASS');self.assertEqual(r['hardware_execution'],'BLOCKED');self.assertFalse(r['hardware_write_authority'])
        self.assertEqual(r['changes'][0]['transaction']['steps'][1]['value'],'s 1 1100 950')
        voltage={'level':1,'voltage_mV':925,'expected':{'clock_MHz':1000,'voltage_mV':950}}
        r=preview(s,request(s,'core_voltage_state',voltage))
        self.assertEqual(r['changes'][0]['transaction']['steps'][1]['value'],'s 1 1000 925')
        self.assertEqual(r['journal_template']['status'],'NOT_RUN')
        for value in (False,-1,1151):
            bad={**voltage,'voltage_mV':value}
            with self.assertRaises(ControlError):preview(s,request(s,'core_voltage_state',bad))
        r=preview(s,request(s,'power_cap',{'microwatts':175000000}))
        self.assertEqual(r['changes'][0]['hardware_safety'],'UNKNOWN')
        for watts in (149,250,300):
            with self.assertRaises(ControlError):preview(s,request(s,'power_cap',{'microwatts':watts*1000000}))
        r=preview(s,request(s,'hbm_clock_state',{'level':1,'clock_MHz':950,'expected':{'clock_MHz':900,'voltage_mV':1000}}))
        self.assertFalse(r['journal_template']['rollback_complete'])

    def test_overlaps_combined_ordering_unsupported_and_self_approval_are_rejected(self):
        s=snapshot();r=request(s)
        r['requests'].append({'control':'core_voltage_state','parameters':{'level':1,'voltage_mV':925,'expected':{'clock_MHz':1000,'voltage_mV':950}}})
        with self.assertRaises(ControlError):preview(s,r)
        r=request(s);r['requests']=[{'control':'core_clock_state','parameters':{'level':0,'clock_MHz':900,'expected':{'clock_MHz':500,'voltage_mV':800}}},
                                     {'control':'core_clock_state','parameters':{'level':1,'clock_MHz':800,'expected':{'clock_MHz':1000,'voltage_mV':950}}}]
        with self.assertRaisesRegex(ControlError,'combined edits'):preview(s,r)
        with self.assertRaises(ControlError):preview(s,request(s,'core_voltage_offset',{'offset_mV':-25}))
        r=request(s);r['hardware_verified']=True
        with self.assertRaises(ControlError):preview(s,r)
        r=request(s);r['binding']['basis_sha256']='0'*64
        with self.assertRaises(ControlError):preview(s,r)
        for value in (True,float('nan'),float('inf')):
            r=request(s);r['requests'][0]['parameters']['clock_MHz']=value
            with self.assertRaises(ControlError):preview(s,r)
            r=request(s);r['requests'][0]['parameters']['expected']['voltage_mV']=value
            with self.assertRaises(ControlError):preview(s,r)

    def test_one_through_four_cards_and_duplicate_identity_isolation(self):
        for count in (1,2,3,4):
            cards=[snapshot(i+1) for i in range(count)];r=fleet({'devices':cards})
            self.assertEqual(len(r['devices']),count)
            self.assertEqual([d['binding_status'] for d in r['devices']],['BOUND_OBSERVATION']*count)
        cards=[snapshot(i+1) for i in range(3)];cards[1]['fingerprint']=cards[0]['fingerprint']
        r=fleet({'devices':cards})
        self.assertEqual([d['binding_status'] for d in r['devices']],['AMBIGUOUS','AMBIGUOUS','BOUND_OBSERVATION'])
        with self.assertRaises(ControlError):configuration({'bdf':cards[0]['identity']['bdf'],'configuration':request(cards[0])},{'devices':cards})
        self.assertEqual(configuration({'bdf':cards[2]['identity']['bdf'],'configuration':request(cards[2])},{'devices':cards})['status'],'PASS')

    def test_json_duplicate_nonfinite_and_symlink_input_rejection(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/'input.json'
            for text in ('{"x":1,"x":2}','{"x":NaN}','{"x":1e1000}'):
                p.write_text(text)
                with self.assertRaises(ControlError):load(p)
            import os
            if os.name=='posix':
                p.write_text('{}');link=Path(t)/'linked.json';link.symlink_to(p)
                with self.assertRaises(ControlError):load(link)


class HardwareDashboard(unittest.TestCase):
    def test_read_only_get_and_authenticated_bounded_preview(self):
        s=snapshot();observation={'devices':[s]}
        with ThreadingHTTPServer(('127.0.0.1',0),Handler) as server:
            server.control_token=b'a'*64
            thread=threading.Thread(target=server.serve_forever);thread.start()
            try:
                with patch('dashboard.__main__.hardware_overview',return_value=overview(observation)):
                    c=HTTPConnection('127.0.0.1',server.server_port);c.request('GET','/api/hardware');response=c.getresponse()
                    data=json.loads(response.read());self.assertEqual(response.status,200);self.assertFalse(data['hardware_write_authority']);c.close()
                origin=f'http://127.0.0.1:{server.server_port}';body={'bdf':s['identity']['bdf'],'configuration':request(s)}
                for extra,payload,expected in [({},body,401),({'Authorization':'Bearer '+'a'*64,'Origin':'http://evil.invalid'},body,403),
                                               ({'Authorization':'Bearer '+'a'*64},{'command':'apply'},400),
                                               ({'Authorization':'Bearer '+'a'*64},body,200)]:
                    with patch('dashboard.hardware.inventory',return_value=observation):
                        c=HTTPConnection('127.0.0.1',server.server_port)
                        c.request('POST','/api/hardware/preview',json.dumps(payload),{'Origin':origin,'Content-Type':'application/json',**extra})
                        response=c.getresponse();data=response.read();self.assertEqual(response.status,expected)
                        if expected==200:
                            value=json.loads(data);self.assertFalse(value['configuration_persisted']);self.assertEqual(value['hardware_execution'],'BLOCKED')
                        c.close()
                self.assertIn('button disabled',HTML)
            finally:server.shutdown();thread.join()


if __name__=='__main__':unittest.main()
