"""Operational CLI integrity and lifecycle regressions; never executes GPUs."""
import json
import os
from pathlib import Path
import subprocess
import sys
from types import SimpleNamespace
import tempfile
import unittest
from unittest.mock import patch
from vegarevive import __main__ as cli

class OperatorLifecycle(unittest.TestCase):
    def test_gpu_workload_collision_releases_the_partial_claim(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = cli.private(Path(tmp) / 'state')
            a, b = ({'identity': {'bdf': addr}} for addr in ('0000:02:00.0', '0000:03:00.0'))
            with cli.gpu_workload(root, [b]):
                with self.assertRaisesRegex(cli.ControlError, '0000:03:00.0 is reserved'):
                    with cli.gpu_workload(root, [a, b]):
                        self.fail('overlapping GPU work was admitted')
                with cli.gpu_workload(root, [a]):
                    pass

    def test_uninstall_removes_only_the_inactive_managed_copy(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = cli.private(Path(tmp) / 'state')
            source = Path(tmp) / 'source'
            source.mkdir()
            for name in ('llama-server', 'llama-bench'):
                (source / name).write_text('fixture')
            args = SimpleNamespace(bin_dir=source, backend='cpu', library_dir=[], ggml_source=None)
            with patch.object(cli.subprocess, 'run', return_value=SimpleNamespace(returncode=0, stdout='', stderr='')):
                installed = cli.install(root, args)
            with cli.runtime_use(root, 'cpu'), self.assertRaisesRegex(ValueError, 'runtime is in use'):
                cli.uninstall(root, 'cpu')
            self.assertEqual(cli.uninstall(root, 'cpu')['status'], 'UNINSTALLED')
            self.assertFalse(Path(installed['bin']).exists())
            self.assertTrue((source / 'llama-server').is_file())
            self.assertEqual(cli.uninstall(root, 'cpu')['status'], 'NOT_INSTALLED')

    def test_install_copies_inputs_and_verifies_helpers_before_any_execution(self):
        with tempfile.TemporaryDirectory() as tmp:
            base=Path(tmp);root=cli.private(base/'state');source=base/'bin';source.mkdir()
            for name in ('llama-server','llama-bench','vr-compute-devices'):
                (source/name).write_bytes(b'fixture retained source');(source/name).chmod(0o600)
            args=SimpleNamespace(bin_dir=source,backend='cpu',library_dir=[],ggml_source=None)
            with patch.object(cli.subprocess,'run',return_value=SimpleNamespace(returncode=0,stdout='test version',stderr='')):
                result=cli.install(root,args)
                runtime=cli.runtime_for(root,'cpu')
                self.assertNotEqual(Path(result['bin']),source)
                self.assertEqual((source/'llama-server').stat().st_mode&0o777,0o600)
                self.assertIn(str(Path(result['bin'])/'vr-compute-devices'),runtime['files'])
                (Path(result['bin'])/'vr-compute-devices').write_bytes(b'changed helper')
                with self.assertRaisesRegex(ValueError,'changed'):cli.runtime_for(root,'cpu')

    def test_changed_copy_is_rejected_before_executing_it(self):
        with tempfile.TemporaryDirectory() as tmp:
            base=Path(tmp);root=cli.private(base/'state');source=base/'bin';source.mkdir()
            for name in ('llama-server','llama-bench'):(source/name).write_bytes(b'original')
            copy=cli.shutil.copytree
            def changed(src,dst,**kwargs):
                result=copy(src,dst,**kwargs);(Path(dst)/'llama-server').write_bytes(b'changed');return result
            args=SimpleNamespace(bin_dir=source,backend='cpu',library_dir=[],ggml_source=None)
            with patch.object(cli.shutil,'copytree',side_effect=changed),patch.object(cli.subprocess,'run') as execute:
                with self.assertRaisesRegex(ValueError,'changed during installation'):cli.install(root,args)
                execute.assert_not_called()

    def test_job_identity_cannot_survive_reboot_or_zombie(self):
        fake=SimpleNamespace(read_text=lambda:'123 (example name) Z '+' '.join(['1']*21))
        with patch.object(cli,'Path',return_value=fake):self.assertIsNone(cli.process_identity(123))
        with tempfile.TemporaryDirectory() as tmp:
            root=cli.private(Path(tmp)/'state');jobdir=cli.private(root/'default')
            cli.save(jobdir/'job.json',{'pid':123,'start_ticks':'oldboot:123','name':'default'})
            with patch.object(cli,'process_identity',return_value='newboot:123'),patch.object(cli.os,'kill') as kill:
                self.assertEqual(cli.stop(root,'default')['status'],'STOPPED');kill.assert_not_called()

    def test_stale_pending_file_does_not_prevent_atomic_state_update(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=cli.private(Path(tmp)/'state');(root/'job.pending').write_text('interrupted')
            cli.save(root/'job.json',{'status':'STOPPED'})
            self.assertEqual(cli.read(root/'job.json')['status'],'STOPPED')

    def test_gpu_absence_is_rejected_before_enumerating_or_launching_runtime(self):
        with patch.object(cli,'devices',return_value={'devices':[]}):
            with self.assertRaisesRegex(ValueError,'absent'):cli.selected_devices('0','hip')
        with patch.dict(os.environ,{'HSA_OVERRIDE_GFX_VERSION':'9.0.0'}):
            with self.assertRaisesRegex(ValueError,'spoofing'):cli.environment({'bin':'/x','libraries':[]},'hip')

    def test_mixed_runtime_inventory_matches_backend_and_pci_device(self):
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / 'vr-compute-devices').touch()
            (Path(tmp) / 'libggml-hip.so').touch()
            runtime = {'bin': tmp, 'libraries': []}
            cards = [{'identity': {'bdf': '0000:04:00.0'}}, {'identity': {'bdf': '0000:02:00.0'}}]
            output = ('Vulkan0\t0000:02:00.0\t800\t1600\n'
                      'ROCm0\t0000:04:00.0\t900\t1600\n'
                      'ROCm1\t0000:02:00.0\t800\t1600\n'
                      'Vulkan1\t0000:04:00.0\t900\t1600\n')
            with (patch.object(cli.subprocess, 'run', return_value=SimpleNamespace(stdout=output)),
                  patch('control.access.kfd_architecture', return_value='gfx900'),
                  patch('rocm.inventory.linked_library', return_value={'architectures': {'gfx900': 1}})):
                self.assertEqual(cli.runtime_names(runtime, 'vulkan', cards), ['Vulkan1', 'Vulkan0'])
                self.assertEqual(cli.runtime_names(runtime, 'hip', cards), ['ROCm0', 'ROCm1'])
                missing = [{'identity': {'bdf': '0000:05:00.0'}}]
                with self.assertRaisesRegex(ValueError, 'did not enumerate exactly one'):
                    cli.runtime_names(runtime, 'vulkan', missing)
            duplicate = output.replace('Vulkan1', 'Vulkan0')
            with patch.object(cli.subprocess, 'run', return_value=SimpleNamespace(stdout=duplicate)):
                with self.assertRaisesRegex(ValueError, 'same device name'):
                    cli.runtime_names(runtime, 'vulkan', cards)

    def test_hip_rejects_gfx900_backend_on_a_gfx902_kfd_node_before_launch(self):
        from control.access import kfd_architecture
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'libggml-hip.so').touch()
            node = root / '1'
            node.mkdir()
            (node / 'properties').write_text('gfx_target_version 90002\nvendor_id 4098\ndevice_id 5597\n'
                                             'location_id 2304\ndomain 0\ndrm_render_minor 128\n')
            card = {'identity': {'bdf': '0000:09:00.0', 'vendor': '0x1002', 'device': '0x15dd'},
                    'access': {'render': {'minor': 128}}}
            self.assertEqual(kfd_architecture(card, root), 'gfx902')
            with (patch('control.access.kfd_architecture', return_value='gfx902'),
                  patch('rocm.inventory.linked_library', return_value={'architectures': {'gfx900': 125}}),
                  patch.object(cli.subprocess, 'run') as launch):
                with self.assertRaisesRegex(ValueError, 'no native gfx902 code objects'):
                    cli.runtime_names({'bin': tmp, 'libraries': []}, 'hip', [card])
                launch.assert_not_called()

    def test_benchmark_requires_all_gguf_shards_and_starts_with_first(self):
        with tempfile.TemporaryDirectory() as tmp:
            first = Path(tmp) / 'model-00001-of-00002.gguf'
            second = Path(tmp) / 'model-00002-of-00002.gguf'
            first.write_bytes(b'GGUF')
            with self.assertRaisesRegex(ValueError, 'missing local GGUF'):
                cli.benchmark_model_files(first)
            second.write_bytes(b'GGUF')
            self.assertEqual(cli.benchmark_model_files(first), [first, second])
            with self.assertRaisesRegex(ValueError, 'first GGUF shard'):
                cli.benchmark_model_files(second)

class HostMemoryAdmission(unittest.TestCase):
    def test_low_ram_and_model_larger_than_budget_are_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            model=Path(tmp)/'model.gguf';model.write_bytes(b'GGUF')
            args=SimpleNamespace(host_reserve_mib=1024,memory_mib=2048)
            with patch('rocm.resources.memory_available',return_value=2*1024**3):
                with self.assertRaisesRegex(ValueError,'exceeds'):cli.memory_budget(model,args,True)
            args.memory_mib=256
            with patch('rocm.resources.memory_available',return_value=4*1024**3):
                with self.assertRaisesRegex(ValueError,'weights'):cli.memory_budget(model,args,True)


@unittest.skipUnless(os.environ.get('VEGAREVIVE_TEST_LLAMA_BIN') and os.environ.get('VEGAREVIVE_TEST_MODEL'),
                     'local llama binaries and permitted tiny model not supplied; no model download or GPU execution in CI')
class RealCpuServer(unittest.TestCase):
    def test_actual_authenticated_inference_and_stop_match_golden_tokens(self):
        import socket
        with tempfile.TemporaryDirectory() as tmp:
            root=cli.private(Path(tmp)/'state')
            args=SimpleNamespace(bin_dir=Path(os.environ['VEGAREVIVE_TEST_LLAMA_BIN']),backend='cpu',library_dir=[],ggml_source=None)
            cli.install(root,args)
            with socket.socket() as sock:sock.bind(('127.0.0.1',0));port=sock.getsockname()[1]
            args=SimpleNamespace(backend='cpu',model=Path(os.environ['VEGAREVIVE_TEST_MODEL']),context=256,threads=1,
                port=port,devices='',board_state=[],tensor_split=None,name='actual-cpu',parallel=1,gpu_layers=0,split_mode='none',
                timeout=45,memory_mib=768,host_reserve_mib=1024)
            try:
                result=cli.serve(root,args);key=Path(result['api_key_file']).read_text()
                from urllib.error import HTTPError
                with self.assertRaises(HTTPError) as denied:cli.http(port,'incorrect-key','/completion',{'prompt':'test','n_predict':1})
                self.assertEqual(denied.exception.code,401)
                tokens=[]
                for _ in range(2):
                    response=cli.http(port,key,'/completion',{'prompt':'Once upon a time','n_predict':8,'seed':1,'temperature':0,'return_tokens':True,'cache_prompt':False})
                    tokens.append(response['tokens'])
                self.assertEqual(tokens,[[432,383,286,261,376,298,315,421]]*2)
                self.assertEqual(result['gpu_execution'],'NOT_RUN')
            except BaseException:
                for log in root.rglob('*.log'):
                    print(str(log),log.read_text(errors='replace')[-3000:])
                raise
            finally:self.assertEqual(cli.stop(root,'actual-cpu')['status'],'STOPPED')
            results=list((root/'actual-cpu').glob('run-*/result.json'))
            self.assertEqual(len(results),1)
            self.assertEqual(json.loads(results[0].read_text())['exit_code'],0)

    def test_real_benchmark_suite_records_all_four_workloads_and_configuration(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = cli.private(Path(tmp) / 'state')
            cli.install(root, SimpleNamespace(bin_dir=Path(os.environ['VEGAREVIVE_TEST_LLAMA_BIN']),
                                             backend='cpu', library_dir=[], ggml_source=None))
            process = subprocess.run(
                [sys.executable, '-m', 'vegarevive', '--state-dir', str(root), 'benchmark', '--backend', 'cpu',
                 '--model', os.environ['VEGAREVIVE_TEST_MODEL'], '--suite', '--threads', '1', '--batch', '128',
                 '--ubatch', '64', '--depth', '32', '--memory-mib', '768', '--timeout', '35'],
                capture_output=True, text=True, timeout=45,
            )
            self.assertEqual(process.returncode, 0, process.stderr)
            report = json.loads(process.stdout)
            self.assertEqual(report['scope'], 'CPU_BENCHMARK')
            self.assertEqual({(row['n_prompt'], row['n_gen']) for row in report['results']},
                             {(512, 0), (2048, 0), (0, 128), (0, 512)})
            for row in report['results']:
                self.assertEqual((row['n_batch'], row['n_ubatch'], row['n_depth']), (128, 64, 32))
                self.assertEqual(len(row['samples_ns']), 3)
            log = Path(report['report']).with_name('stderr.log').read_text()
            self.assertIn('llama_model_loader: loaded meta data', log)
            self.assertEqual(report['observed_offloaded_layers'], [])
            self.assertEqual(report['energy'], 'UNAVAILABLE')
