"""Regression for the short/reused power-window defect reported by Blot."""
from copy import deepcopy
from hashlib import sha256
import unittest
from benchmarks import community as bench
from test_phase11_benchmarks import declaration, raw


class MeasuredEnergy(unittest.TestCase):
    def fixture(self):
        p=declaration();p['power']['scope']='WALL_SYSTEM_METER'
        trace={'scope':'WALL_SYSTEM_METER','clock':'monotonic_same_host','max_gap_seconds':1,
               'samples':[{'monotonic':i,'power_W':100+i} for i in range(33)]}
        p['power']['trace_sha256']=sha256(bench.canonical(trace)).hexdigest()
        windows={};at=0
        for label in bench.WORKLOADS:
            windows[label]=[]
            for duration in (1,2,4):
                windows[label].append([at,at+duration]);at+=duration
        return p,trace,windows

    def test_blot_half_second_window_cannot_cover_long_repeated_runs(self):
        p,t,w=self.fixture()
        for label in w:w[label]=[[0,.5]]*3
        with self.assertRaisesRegex(ValueError,'duration'):
            bench.normalize(raw(p),p,trace=t,windows=w)

    def test_same_duration_but_reused_interval_is_rejected(self):
        p,t,w=self.fixture();w['TG512']=deepcopy(w['TG128'])
        with self.assertRaisesRegex(ValueError,'reused'):
            bench.normalize(raw(p),p,trace=t,windows=w)

    def test_exact_disjoint_windows_integrate_power_and_completed_tokens(self):
        p,t,w=self.fixture();r=bench.normalize(raw(p),p,trace=t,windows=w)
        e=r['measurements'][0]['energy'][1]
        self.assertEqual(e['energy_J'],204)
        self.assertEqual(e['completed_tokens'],512)
        self.assertEqual(e['energy_per_token_J'],204/512)
        self.assertEqual([e['start_monotonic'],e['end_monotonic']],[1,3])
        with self.assertRaisesRegex(ValueError,'reused across'):
            bench.compare(r,deepcopy(r),'runtime')

    def test_gaps_or_missing_windows_make_energy_unavailable(self):
        p,t,w=self.fixture();t['samples'][2]['power_W']=None
        p['power']['trace_sha256']=sha256(bench.canonical(t)).hexdigest()
        r=bench.normalize(raw(p),p,trace=t,windows=w)
        self.assertIsNone(r['measurements'][0]['energy'][1]['energy_J'])
        del w['TG128'];r=bench.normalize(raw(p),p,trace=t,windows=w)
        self.assertTrue(all(e['status']=='UNAVAILABLE' for e in r['measurements'][2]['energy']))

    def test_incomplete_tokens_and_bad_timestamps_are_rejected(self):
        p,t,w=self.fixture();r=raw(p);r[0]['completed_tokens']=[512,511,512]
        with self.assertRaisesRegex(ValueError,'incomplete'):bench.normalize(r,p)
        w['PP512'][0]=[0,float('nan')]
        with self.assertRaises(ValueError):bench.normalize(raw(p),p,trace=t,windows=w)
        with self.assertRaises(ValueError):bench.integrate([[0,100],[1,-1]],0,1,1)
