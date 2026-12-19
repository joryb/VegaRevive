"""Synthetic board, telemetry and bounded process fixtures; no physical certification."""

from copy import deepcopy
from hashlib import sha256
from importlib import import_module
import gzip
import json
import os
from pathlib import Path
from types import SimpleNamespace
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import Mock, patch

from control.sysfs import ControlError
from control.thermal import ThermalPolicy, KernelFaultMonitor, SysfsSampler, supervise
from validation.stock import (create, load, plan, dual_plan, update, require, backup_intake,
                              original, command_for, numerical_result, private_directory)

FINGERPRINT = 'f' * 64
BDF = '0000:03:00.0'
fixture = import_module('test_phase3_firmware')


def policy():
    return ThermalPolicy.from_document({'board': 'MI25-A', 'fingerprint': FINGERPRINT,
        'temperatures_mC': {'temp1_input': 75000, 'temp3_input': 80000},
        'power_max_uW': 150000000, 'minimum_rpm': 1000, 'maximum_age_s': 3,
        'evidence': 'SYNTHETIC reviewed policy; not a proposed physical operating range'}, 'MI25-A', FINGERPRINT)


def sample():
    return {'fingerprint': FINGERPRINT, 'monotonic': time.monotonic(),
            'temperatures_mC': {'temp1_input': 45000, 'temp3_input': 50000},
            'power_uW': 90000000, 'rpm': 1500, 'driver_faults': [], 'fault_monitor': 'PASS'}


class ThermalQualification(unittest.TestCase):
    def test_gpu_fan_is_not_an_external_tachometer(self):
        for chip in ("amdgpu", "nouveau", None):
            with self.subTest(chip=chip), patch("control.thermal.read", return_value=chip):
                with self.assertRaisesRegex(ControlError, "non-GPU"):
                    SysfsSampler(None, "/sys/class/hwmon/hwmon4/fan1_input", None)

    def test_reassigned_tachometer_stops_sampling(self):
        tach = "/sys/class/hwmon/hwmon4/fan1_input"
        original = Path("/sys/devices/a/fan1_input")
        for chip, target in (("other", original), ("nct6775", Path("/sys/devices/b/fan1_input"))):
            with (
                self.subTest(chip=chip, target=target),
                patch("control.access.accessible", return_value=True),
                patch("control.thermal.read", side_effect=["nct6775", None, chip, None]),
                patch.object(Path, "resolve", side_effect=[original, target]),
            ):
                sampler = SysfsSampler(Mock(), tach, None)
                with self.assertRaisesRegex(ControlError, "tachometer controller changed"):
                    sampler()

    def test_cutoff_retains_rejected_sample_outside_accepted_history(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            rows = iter([90000000, 150000000, 151000000])
            def collect():
                return dict(sample(), power_uW=next(rows), power_source="power1_input")
            run = supervise([sys.executable, "-c", "import time; time.sleep(5)"],
                            2, collect, policy(), root)
            self.assertEqual(run["status"], "FAIL")
            self.assertEqual(run["cleanup"]["status"], "PASS")
            self.assertEqual(run["recent_samples"][-1]["power_uW"], 150000000)
            with gzip.open(root / run["telemetry_file"], "rt") as trace:
                last = json.loads(trace.readlines()[-1])
            self.assertEqual(last["sample"]["power_uW"], 151000000)
            self.assertEqual(last["rejection"], run["failure"])
            self.assertIn("150000000", run["failure"])

    def test_missing_stale_invalid_fault_and_disappearing_device_fail_closed(self):
        p = policy()
        good = sample()
        self.assertEqual(p.check(good, time.monotonic()), good)
        mutations = (
            ('temperatures_mC', {}), ('temperatures_mC', {'temp1_input': 45000, 'temp3_input': 80000}),
            ('temperatures_mC', {'temp1_input': 45000, 'temp3_input': 50000, 'temp4_input': 45000}),
            ('power_uW', None), ('power_uW', float('nan')), ('rpm', 0), ('rpm', None),
            ('driver_faults', ['ring timeout']), ('driver_faults', None), ('fault_monitor', 'UNKNOWN'),
            ('monotonic', time.monotonic() - 10), ('monotonic', time.monotonic() + 10),
            ('fingerprint', 'changed'),
        )
        for key, value in mutations:
            bad = deepcopy(good); bad[key] = value
            with self.subTest(key=key,value=value), self.assertRaises(ControlError):
                p.check(bad, time.monotonic())
        with self.assertRaises(ControlError):
            ThermalPolicy.from_document({'status': 'VERIFIED'}, 'MI25-A', FINGERPRINT)

    def test_journal_cursor_faults_and_permissions_are_explicit(self):
        responses = iter((b'{"MESSAGE":"amdgpu boot"}\n-- cursor: initial\n',
                          b'{"MESSAGE":"amdgpu ring timeout"}\n-- cursor: next\n', b''))
        commands=[]
        def run(command, **kw):
            commands.append(command)
            kw['stdout'].write(next(responses));kw['stdout'].flush()
            return SimpleNamespace(returncode=0)
        monitor=KernelFaultMonitor(BDF,run)
        self.assertEqual(monitor.sample(), [])
        self.assertEqual(monitor.sample(), ['amdgpu ring timeout'])
        self.assertEqual(monitor.sample(), [])
        self.assertIn('initial',commands[1])
        def denied(command, **kw): return SimpleNamespace(returncode=1)
        with self.assertRaises(ControlError): KernelFaultMonitor(BDF,denied).sample()

    def test_supervisor_success_timeout_cancel_thermal_abort_and_cleanup_failure(self):
        with tempfile.TemporaryDirectory() as temporary:
            root=Path(temporary)
            def attempt(name, command, **kw):
                directory=root/name;directory.mkdir(mode=0o700)
                return supervise(command,kw.pop('timeout',2),kw.pop('sampler',sample),policy(),directory,
                                 poll_s=0.01,**kw)
            good=attempt('good',[sys.executable,'-c','print("{\\"status\\":\\"PASS\\"}")'])
            self.assertEqual(good['status'],'PASS');self.assertEqual(good['cleanup']['status'],'PASS')
            self.assertEqual(good['physical_certification'],'NOT_RUN')
            with patch.dict(os.environ, {'GGML_BACKEND_PATH': '/unregistered-backend.so'}):
                isolated = attempt('isolated', [sys.executable, '-c',
                    'import json,os; print(json.dumps([os.environ.get("GGML_BACKEND_PATH"),'
                    'os.environ.get("VR_TEST_VALUE")]))'], workload_env={'VR_TEST_VALUE': 'isolated'})
            self.assertEqual(isolated['result'], [None, 'isolated'])
            sleeping=[sys.executable,'-c','import time; time.sleep(3)']
            timed=attempt('timeout',sleeping,timeout=0.03)
            self.assertEqual(timed['status'],'TIMEOUT');self.assertEqual(timed['cleanup']['status'],'PASS')
            calls=0
            def cancel():
                nonlocal calls
                calls+=1;return calls>2
            stopped=attempt('cancel',sleeping,canceled=cancel)
            self.assertEqual(stopped['status'],'CANCELED')
            ticks=0
            def failure():
                nonlocal ticks
                ticks+=1; row=sample()
                if ticks>3: row['rpm']=0
                return row
            hot=attempt('fan-failed',sleeping,sampler=failure)
            self.assertEqual(hot['status'],'FAIL');self.assertIn('cooling',hot['failure'])
            with patch('control.thermal.cleanup',return_value={'status':'FAIL','errors':['fixture cleanup failed']}):
                broken=attempt('cleanup',[sys.executable,'-c','print("{}")'])
                self.assertEqual(broken['status'],'FAIL')
            self.assertFalse(any(name=='HSA_OVERRIDE_GFX_VERSION' for name in good.get('environment',{})))

    def test_independent_watchdog_stops_workload_after_supervisor_death(self):
        with tempfile.TemporaryDirectory() as temporary:
            directory=Path(temporary)
            attempt=directory/'attempt';attempt.mkdir(mode=0o700)
            pidfile=directory/'target.pid'
            target=f"import os,time; from pathlib import Path; Path({str(pidfile)!r}).write_text(str(os.getpid())); time.sleep(30)"
            code=("import sys,time; from pathlib import Path; from control.thermal import ThermalPolicy,supervise; "
                  "p=ThermalPolicy('MI25-A','f'*64,{'temp1_input':75000},150000000,1000,3,'SYNTHETIC'); "
                  "sampler=lambda:{'fingerprint':'f'*64,'monotonic':time.monotonic(),'temperatures_mC':{'temp1_input':45000},"
                  "'power_uW':90000000,'rpm':1500,'driver_faults':[],'fault_monitor':'PASS'}; "
                  f"supervise([sys.executable,'-c',{target!r}],20,sampler,p,Path({str(attempt)!r}))")
            outer=subprocess.Popen([sys.executable,'-c',code],stdout=subprocess.DEVNULL,stderr=subprocess.PIPE,
                                   start_new_session=True)
            child=None
            try:
                deadline=time.monotonic()+5
                while not pidfile.exists() and time.monotonic()<deadline:time.sleep(0.02)
                self.assertTrue(pidfile.exists(),outer.stderr.read() if outer.poll() is not None else 'target did not start')
                child=int(pidfile.read_text());outer.kill();outer.wait(timeout=2)
                deadline=time.monotonic()+3
                running=True
                while time.monotonic()<deadline:
                    path=Path(f'/proc/{child}/stat')
                    if not path.exists() or path.read_text().split()[2]=='Z':
                        running=False;break
                    time.sleep(0.025)
                self.assertFalse(running,'watchdog left an executing target after supervisor death')
            finally:
                if outer.poll() is None:outer.kill();outer.wait(timeout=2)
                outer.stderr.close()
                if child is not None:
                    try:os.kill(child,9)
                    except ProcessLookupError:pass


class StockBoardRunner(unittest.TestCase):
    def test_two_independent_board_records_and_stage_prerequisites(self):
        with tempfile.TemporaryDirectory() as temporary:
            root=Path(temporary)
            a=create(root/'a','MI25-A','SERIAL-A','MFG-A','observed laminate A','operator')
            b=create(root/'b','MI25-B','SERIAL-B','MFG-B','observed laminate B','operator')
            self.assertNotEqual(a['serial'],b['serial'])
            self.assertFalse(plan(a)['stock_baseline_complete'])
            self.assertEqual(dual_plan(a,b)['status'],'BLOCKED')
            self.assertFalse(dual_plan(a,b)['unified_vram'])
            with self.assertRaises(ControlError): require(a,'hip')
            with self.assertRaises(ControlError): dual_plan(a,deepcopy(a))
            self.assertEqual(load(root/'a')['board'],'MI25-A')
            pointer=a['passed']['board']
            evidence=root/'a'/pointer['file']
            evidence.write_text('{}')
            with self.assertRaisesRegex(ControlError,'digest'): load(root/'a')

    def test_original_backup_is_per_board_and_never_overwritten(self):
        with tempfile.TemporaryDirectory() as temporary:
            root=Path(temporary)
            a=create(root/'a','MI25-A','SERIAL-A','MFG-A','color A','operator')
            update(root/'a',a,'power_cooling',{'status':'PASS','scope':'SYNTHETIC fixture'})
            raw=fixture.synthetic_rom()
            reads=[]
            for index in range(3):
                path=root/f'read-{index}.rom';path.write_bytes(raw);reads.append(path)
            args=SimpleNamespace(independent_reads=True,programmer_voltage_verified=True,recovery_verified=True,
                                 archive=root/'backup',chip_model='SYNTHETIC CHIP',chip_bytes=len(raw),reads=reads)
            backup_intake(root/'a',a,args)
            self.assertEqual(original(a),sha256(raw).hexdigest())
            with self.assertRaises(FileExistsError): backup_intake(root/'a',a,args)
            changed=deepcopy(a);changed['board']='MI25-B'
            with self.assertRaises(ControlError): original(changed)
            # The test owns the read-only fixture and restores permissions for cleanup.
            (root/'backup').chmod(0o700)
            for path in (root/'backup').iterdir():path.chmod(0o600)

    def test_untrusted_stage_labels_and_wrong_device_numerics_do_not_qualify(self):
        state={'board':'MI25-A','serial':'A','passed':{},'binding':{'bdf':BDF}}
        with self.assertRaises(ControlError): require(state,'thermal_30m')
        report={'status':'PASS','exit_code':0,'cleanup':{'status':'PASS'},'result':{
            'status':'PASS','scope':'cpu_fixture','cpu_fallback':True,'checked_elements':64,
            'device':{'pci':BDF,'vendor_id':0x1002,'device_type':2}}}
        self.assertFalse(numerical_result('opencl',report,BDF))
        report['result'].update(scope='physical_gpu',cpu_fallback=False)
        report['result']['device']['device_type']=4
        self.assertTrue(numerical_result('opencl',report,BDF))
        self.assertFalse(numerical_result('opencl',report,'0000:04:00.0'))
        args=SimpleNamespace(hip_index=0,hip_lab=None,torch_lab=None)
        with self.assertRaises(ControlError): command_for('arbitrary',state,args)
        self.assertNotIn('shell',command_for('hip',state,args))
        stable={'status':'PASS','scope':'GPU_NUMERICAL_PASS','architecture':'gfx900','bdf':BDF,
                'requested_seconds':10,'observed_seconds':10.1,'verified_iterations':100,
                'matrix':512,'checked_outputs_per_iteration':512**2,'cancelled':False}
        report['result']=stable
        self.assertTrue(numerical_result('thermal_10s',report,BDF))
        for key,value in (('matrix','512'),('observed_seconds',float('nan')),('verified_iterations',0),
                          ('scope','SYNTHETIC_PASS'),('bdf','0000:04:00.0'),('cancelled',True)):
            broken=deepcopy(report);broken['result'][key]=value
            self.assertFalse(numerical_result('thermal_10s',broken,BDF))

    def test_evidence_invalidation_and_unsafe_paths(self):
        with tempfile.TemporaryDirectory() as temporary:
            root=Path(temporary);a=create(root/'a','MI25-A','A','M','color','operator')
            for stage in ('power_cooling','backup','pci','driver','hip'):
                update(root/'a',a,stage,{'status':'PASS','scope':'SYNTHETIC fixture'})
            with self.assertRaisesRegex(ControlError,'lacks its collector evidence'):
                load(root/'a')
            update(root/'a',a,'backup',{'status':'FAIL','scope':'SYNTHETIC fixture'})
            self.assertNotIn('hip',a['passed']);self.assertNotIn('backup',a['passed'])
            (root/'alias').symlink_to(root/'a',target_is_directory=True)
            with self.assertRaises(ControlError): private_directory(root/'alias')
            with self.assertRaises(ControlError): create(root/'a','MI25-B','B','M','color','operator')


if __name__=='__main__':unittest.main()
