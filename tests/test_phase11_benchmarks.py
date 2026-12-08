"""Offline benchmark contracts; synthetic timings are never hardware results."""
from copy import deepcopy
from hashlib import sha256
import json
import os
from pathlib import Path
import tempfile
import unittest
from benchmarks import community as bench


def declaration(gpu=False):
    d='a'*64
    return {'schema':1,'backend':'hip' if gpu else 'cpu',
        'model':{'repository':'fixture/model','revision':'b'*40,'quantization':'Q4_K_M',
            'license_metadata_sha256':d,'license_review':'OPERATOR_REVIEWED',
            'files':[{'file':'fixture.gguf','sha256':d,'bytes':1024}]},
        'build':{'llama_commit':'c'*40,'binary_sha256':d,'compiler_sha256':d,'help_sha256':d,'receipt_sha256':d,
            'compiler_version':'fixture compiler','flags':['GGML_HIP=ON' if gpu else 'GGML_HIP=OFF'],
            'flash_attention_syntax':'on-off','device_separator':'/'},
        'runtime':{'version':'fixture runtime','manifest_sha256':d,'image_digest':None},
        'host':{'board':'fixture board','cpu_model':'fixture CPU','kernel_release':'fixture kernel','driver':'fixture driver',
            'ram_bytes':32*1024**3,'topology_sha256':d},
        'configuration':{'threads':4,'batch':2048,'ubatch':512,'gpu_layers':99 if gpu else 0,'flash_attention':False,
            'cache_type_k':'f16','cache_type_v':'f16','split_mode':'layer' if gpu else 'none','tensor_split':[1] if gpu else []},
        'devices':[{'bdf':'0000:03:00.0','architecture':'gfx900','runtime_index':0,'runtime_name':'ROCm0',
            'fingerprint_sha256':d,'firmware_sha256':d,'binding_receipt_sha256':d,'firmware_foundation':'Stock'}] if gpu else [],
        'offload':{'log_sha256':d,'observed_layers':33 if gpu else 0,'per_device':[]},
        'power':{'policy_sha256':d,'scope':'UNAVAILABLE','trace_sha256':None}}


def raw(declared):
    c=declared['configuration']
    return [{'n_prompt':p,'n_gen':g,'samples_ns':[1000000000,2000000000,4000000000],
        'build_commit':'c'*7,'model_filename':'/fixture/fixture.gguf','n_gpu_layers':c['gpu_layers'],
        'n_threads':c['threads'],'n_batch':c['batch'],'n_ubatch':c['ubatch'],'flash_attn':False,
        'n_depth':0,'type_k':c['cache_type_k'],'type_v':c['cache_type_v'],'split_mode':c['split_mode'],
        'no_kv_offload':False,'devices':'/'.join(d['runtime_name'] for d in declared['devices']) or 'none',
        'tensor_split':'/'.join(format(v,'.2f') for v in c['tensor_split']) or '0.00',
        'backends':'ROCm' if declared['backend']=='hip' else 'CPU'}
        for p,g in bench.WORKLOADS.values()]


class BenchmarkProtocol(unittest.TestCase):
    def test_four_separate_commands_bound_explicit_configuration_without_execution(self):
        p=declaration(True);p['devices'].append({**p['devices'][0],'bdf':'0000:04:00.0','runtime_index':1,'runtime_name':'ROCm1'})
        p['configuration']['tensor_split']=[2,1]
        base=Path(tempfile.gettempdir()).resolve()/'fixture'
        result=bench.plan(p,base/'llama-bench',base/'fixture.gguf')
        self.assertEqual(result['execution'],'NOT_RUN');self.assertFalse(result['hardware_write_authority'])
        self.assertEqual([r['workload'] for r in result['commands']],list(bench.WORKLOADS))
        for row,(prompt,generation) in zip(result['commands'],bench.WORKLOADS.values()):
            argv=row['argv'];self.assertEqual(argv[argv.index('-p')+1],str(prompt));self.assertEqual(argv[argv.index('-n')+1],str(generation))
            self.assertEqual(argv[argv.index('-dev')+1],'ROCm0/ROCm1');self.assertEqual(argv[argv.index('-ts')+1],'2/1')
            self.assertNotIn('--no-warmup',argv);self.assertEqual(argv[argv.index('-d')+1],'0')
        p['build']['flash_attention_syntax']='0-1'
        argv=bench.plan(p,base/'x',base/'fixture.gguf')['commands'][0]['argv']
        self.assertEqual(argv[argv.index('-fa')+1],'0')

    def test_reject_missing_exact_identity_cpu_fallback_duplicate_devices_and_license(self):
        mutations=[lambda p:p['model'].update(revision='main'),lambda p:p['build'].update(binary_sha256='unknown'),
            lambda p:p['model'].update(license_review='NOT_REVIEWED'),lambda p:p['offload'].update(observed_layers=0),
            lambda p:p['devices'].append(deepcopy(p['devices'][0])),lambda p:p.update(hardware_certification='PASS'),
            lambda p:p['runtime'].update(image_digest='latest')]
        for mutate in mutations:
            p=declaration(True);mutate(p)
            with self.subTest(p=p):
                with self.assertRaises(ValueError):bench.provenance(p)

    def test_recomputes_repeat_rates_and_pooled_throughput_with_clear_semantics(self):
        p=declaration();result=bench.normalize(raw(p),p);row=result['measurements'][0]
        self.assertEqual(row['sample_tokens_per_second'],[512,256,128])
        self.assertAlmostEqual(row['mean_tokens_per_second'],896/3)
        self.assertAlmostEqual(row['pooled_tokens_per_second'],1536/7)
        self.assertEqual(row['throughput_kind'],'PROMPT_PROCESSING_TOKENS_PER_SECOND')
        self.assertEqual(result['measurements'][2]['throughput_kind'],'SINGLE_SEQUENCE_GENERATION_TOKENS_PER_SECOND')
        self.assertEqual(result['hardware_certification'],'NOT_RUN');self.assertIsNone(result['observed_participating_gpu_count'])
        self.assertIsNone(row['energy'][0]['energy_J'])

    def test_reject_combined_duplicate_incomplete_or_mismatched_measurements(self):
        p=declaration()
        for mutate in [lambda r:r[0].update(n_gen=128),lambda r:r.append(deepcopy(r[0])),lambda r:r.pop(),
            lambda r:r[0].update(n_threads=8),lambda r:r[0].update(samples_ns=[1,2]),
            lambda r:r[0].update(samples_ns=[1,2,float('inf')]),lambda r:r[0].update(build_commit='d'*7),
            lambda r:r[0].update(flash_attn='false'),lambda r:r[0].update(type_k='q8_0'),
            lambda r:r[0].update(type_v='q8_0'),lambda r:r[0].update(split_mode='row'),
            lambda r:r[0].update(n_depth=32768),lambda r:r[0].update(no_kv_offload=True),
            lambda r:r[0].update(devices='auto'),lambda r:r[0].update(tensor_split='1.00')]:
            r=raw(p);mutate(r)
            with self.assertRaises(ValueError):bench.normalize(r,p)

    def test_bounded_portable_json_rejects_duplicates_nonfinite_and_symlink(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'input'
            for data in ['{"x":1,"x":2}','{"x":NaN}','{"ignored":1e9999}']:
                path.write_text(data)
                with self.assertRaises(ValueError):bench.load(path)
            path.write_text('{}');link=Path(tmp)/'link';link.symlink_to(path)
            with self.assertRaises(ValueError):bench.load(link)
            self.assertEqual(bench.load(path,with_digest=True),({},sha256(b'{}').hexdigest()))
            raw=b'{\r\n"x":1\r\n}';path.write_bytes(raw)
            self.assertEqual(bench.load(path,with_digest=True),({'x':1},sha256(raw).hexdigest()))

    @unittest.skipUnless(hasattr(os,'mkfifo'),'POSIX FIFO fixture unavailable on Windows; regular/symlink/JSON checks run independently')
    def test_posix_fifo_input_is_rejected_without_blocking(self):
        with tempfile.TemporaryDirectory() as tmp:
            fifo=Path(tmp)/'fifo';os.mkfifo(fifo)
            with self.assertRaises(ValueError):bench.load(fifo)


class PowerAndComparisons(unittest.TestCase):
    def test_bracketed_trapezoids_gaps_missing_samples_and_monotonic_validation(self):
        self.assertEqual(bench.integrate([[0,10],[2,30]],.5,1.5,2),20)
        for samples in [[[0,10],[2,30]],[[0,None],[2,30]],[[1,10],[2,30]]]:
            self.assertIsNone(bench.integrate(samples,0,2,1))
        with self.assertRaises(ValueError):bench.integrate([[0,10],[0,10]],0,1,1)

    def test_gpu_package_sensor_units_binding_and_energy_per_token(self):
        p=declaration(True);p['power']['scope']='GPU_PACKAGE_SENSOR_ESTIMATE';bdf=p['devices'][0]['bdf']
        trace={'scope':p['power']['scope'],'clock':'monotonic_same_host','max_gap_seconds':2,
            'devices':{bdf:[{'monotonic':i,'power_uW':100000000,'power_source':'power1_average','fingerprint':'a'*64} for i in (0,1,2)]}}
        p['power']['trace_sha256']=sha256(bench.canonical(trace)).hexdigest()
        e=bench.energy(trace,p,[.5,1.5],128)
        self.assertEqual(e['energy_J'],100);self.assertEqual(e['energy_per_token_J'],100/128)
        self.assertEqual(e['scope'],'GPU_PACKAGE_SENSOR_ESTIMATE');self.assertEqual(e['hardware_sensor_timestamp'],'UNAVAILABLE')
        wrong=deepcopy(p);wrong['devices'][0]['fingerprint_sha256']='b'*64
        with self.assertRaises(ValueError):bench.energy(trace,wrong,[.5,1.5],128)
        trace['clock']='wall';p['power']['trace_sha256']=sha256(bench.canonical(trace)).hexdigest()
        with self.assertRaises(ValueError):bench.energy(trace,p,[.5,1.5],128)

    def test_wall_meter_is_independent_scope_missing_trace_never_zero(self):
        p=declaration();p['power']['scope']='WALL_SYSTEM_METER'
        trace={'scope':'WALL_SYSTEM_METER','clock':'monotonic_same_host','max_gap_seconds':2,
            'samples':[{'monotonic':0,'power_W':200},{'monotonic':2,'power_W':200}]}
        p['power']['trace_sha256']=sha256(bench.canonical(trace)).hexdigest()
        self.assertEqual(bench.energy(trace,p,[0,2],512)['energy_J'],400)
        self.assertIsNone(bench.energy(None,p,[0,2],512)['energy_J'])

    def test_comparison_flags_host_and_model_confounds_and_never_causal_claims(self):
        p=declaration(True);a=bench.normalize(raw(p),p);q=deepcopy(p);q['runtime']['version']='other'
        b=bench.normalize(raw(q),q);r=bench.compare(a,b,'runtime')
        self.assertEqual(r['status'],'CONTROLLED_INPUT_DECLARATIONS');self.assertFalse(r['causal_speedup_established'])
        q['host']['board']='other';b=bench.normalize(raw(q),q)
        self.assertIn('host',bench.compare(a,b,'runtime')['confounds'])
        q['model']['quantization']='Q8_0';b=bench.normalize(raw(q),q)
        self.assertTrue(all(row['descriptive_B_over_A'] is None for row in bench.compare(a,b,'runtime')['ratios']))

    def test_compiler_build_changes_are_bound_and_firmware_cannot_swap_devices(self):
        p=declaration(True);a=bench.normalize(raw(p),p);q=deepcopy(p);q['build']['binary_sha256']='b'*64
        b=bench.normalize(raw(q),q);self.assertIn('build_artifact',bench.compare(a,b,'runtime')['confounds'])
        q['build']['compiler_version']='other';b=bench.normalize(raw(q),q)
        self.assertEqual(bench.compare(a,b,'compiler')['status'],'CONTROLLED_INPUT_DECLARATIONS')
        q=deepcopy(p);q['devices'][0]['firmware_sha256']='b'*64;b=bench.normalize(raw(q),q)
        self.assertEqual(bench.compare(a,b,'firmware')['status'],'CONTROLLED_INPUT_DECLARATIONS')
        q['devices'][0]['bdf']='0000:04:00.0';b=bench.normalize(raw(q),q)
        self.assertIn('device_identity',bench.compare(a,b,'firmware')['confounds'])


if __name__=='__main__':unittest.main()
