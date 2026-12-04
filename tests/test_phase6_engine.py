"""Explicit simulation of scheduling, ownership, cancellation and cleanup gates."""
from copy import deepcopy
from pathlib import Path
import json
import os
import subprocess
import sys
import tempfile
import time
import unittest
from control.engine import Queue,validate
from control.thermal import worker
from control import reservations


def spec(name='first',cards=1):
    return {'id':name,'kind':'hip-transfers','bytes':4096,'repeats':3,'memory_bytes':1024**2,
            'devices':[{'hip_index':i,'bdf':f'0000:{i+3:02x}:00.0'} for i in range(cards)]}


class ManagedJobs(unittest.TestCase):
    def test_one_to_four_card_jobs_release_reservations(self):
        with tempfile.TemporaryDirectory() as base:
            for count in range(1,5):
                q=Queue(Path(base)/str(count),simulation=True);q.submit(spec(cards=count));r=q.run()
                self.assertEqual(r['jobs']['first']['status'],'PASS')
                self.assertEqual(r['jobs']['first']['result']['scope'],'synthetic')
                self.assertEqual(reservations.load(q.reserved),{})

    def test_conflicting_jobs_wait_and_cancellation_is_durable(self):
        with tempfile.TemporaryDirectory() as base:
            q=Queue(Path(base)/'queue',simulation=True)
            q.submit(spec('first'));q.submit(spec('second'));q.submit(spec('cancelled'))
            q.cancel('cancelled');r=q.run()
            self.assertEqual([r['jobs'][k]['status'] for k in ('first','second','cancelled')],['PASS','PASS','CANCELED'])
            self.assertEqual(Queue(q.directory,simulation=True).read(),r)
            with self.assertRaises(ValueError):q.submit(spec('first'))
            with self.assertRaises(ValueError):Queue(q.directory,simulation=False)

    def test_oom_malformed_scope_and_failed_cleanup_never_admit(self):
        bad=spec();bad['devices'][0]['bdf']=None
        with self.assertRaises(ValueError):validate(bad)
        with tempfile.TemporaryDirectory() as base:
            q=Queue(Path(base)/'queue',simulation=True)
            huge=spec('oom');huge['memory_bytes']=17*1024**3;q.submit(huge)
            failed=spec('bad');failed['fixture_fault']='cleanup';q.submit(failed)
            r=q.run();self.assertEqual(r['jobs']['bad']['status'],'FAIL')
            self.assertTrue(reservations.load(q.reserved))
            self.assertEqual(r['jobs']['oom']['status'],'BLOCKED')
            with self.assertRaises(ValueError):q.recover()
            q.recover(confirmed_processes_stopped=True)
            self.assertFalse(reservations.load(q.reserved))

    def test_no_physical_dispatch_from_synthetic_or_unqualified_records(self):
        with tempfile.TemporaryDirectory() as base:
            q=Queue(Path(base)/'queue')
            with self.assertRaises(ValueError):q.submit(spec())
            with self.assertRaises(ValueError):q.run()
            with self.assertRaises(ValueError):q.cancel('unknown')


class ThermalLease(unittest.TestCase):
    def test_alive_supervisor_with_stale_sensor_lease_terminates_owned_workload(self):
        with tempfile.TemporaryDirectory() as base:
            lease=Path(base)/'heartbeat';lease.write_text(str(time.monotonic()))
            command=[sys.executable,'-m','control.thermal','--worker',str(os.getpid()),'10',
                     json.dumps([sys.executable,'-c','import time; time.sleep(20)']),str(lease),'.15']
            process=subprocess.Popen(command,start_new_session=True,stdout=subprocess.DEVNULL,stderr=subprocess.PIPE)
            try:
                process.wait(timeout=3)
                self.assertNotEqual(process.returncode,0)
            finally:
                if process.poll() is None:os.killpg(process.pid,9);process.wait()
                process.stderr.close()
