from copy import deepcopy
import unittest
from unittest.mock import patch
from inference.configuration import arguments,device_argument
from inference.llama_lab import discover_vulkan_group
from rocm.lab import LabError


class MultiVulkan(unittest.TestCase):
    def test_relative_artifacts_are_bound_before_server_changes_directory(self):
        from pathlib import Path
        import tempfile
        from inference.llama_lab import server_session
        with tempfile.TemporaryDirectory() as t,patch('inference.llama_lab.subprocess.Popen') as launch,patch('inference.llama_lab.request',return_value={'status':'ok'}):
            launch.return_value.__enter__.return_value.poll.return_value=None
            with server_session(Path('relative-server'),Path('relative-model'),Path(t)/'log',Path(t)):
                pass
            argv=launch.call_args.args[0]
            self.assertEqual(argv[0],Path('relative-server').absolute())
            self.assertEqual(argv[argv.index('--model')+1],Path('relative-model').absolute())
    def test_portable_imports_do_not_require_posix_build_locks(self):
        import subprocess,sys
        code="""import sys
sys.modules['fcntl']=None
from inference.llama_lab import discover_vulkan_group
from rocm.lab import use_workspace,LabError
from pathlib import Path
try:
    with use_workspace(Path('must-not-be-created'),create=True):
        raise AssertionError('unsupported lock must not be bypassed')
except LabError as error:
    assert 'POSIX file locking' in str(error)
assert not Path('must-not-be-created').exists()
"""
        subprocess.run([sys.executable,'-c',code],check=True,timeout=10)
    def test_noncontiguous_names_and_layer_split_arguments(self):
        output='Vulkan3\t0000:04:00.0\t100\t200\nVulkan0\t0000:01:00.0\t100\t200\n'
        with patch('inference.llama_lab.subprocess.check_output',return_value=output):
            selected=discover_vulkan_group('fixture',['0000:01:00.0','0000:04:00.0'])
        config={'tensor_split':[1,2],'split_mode':'layer','context':512,'kv_on_cpu':True}
        self.assertEqual(device_argument(selected,config),'Vulkan0,Vulkan3')
        argv=arguments(config,gpu=True);self.assertIn('--no-kv-offload',argv);self.assertEqual(argv[-4:],['--split-mode','layer','--tensor-split','1,2'])
        with self.assertRaises(ValueError):device_argument(selected,{'tensor_split':[1,2,3]})
        with self.assertRaises(ValueError):device_argument([selected[0],selected[0]],config)
    def test_five_noncontiguous_devices_have_independent_split_weights(self):
        order = [4, 9, 2, 8, 11]
        bdfs = [f'0000:{i:02x}:00.0' for i in order]
        output = ''.join(f'Vulkan{i}\t{bdf}\t100\t200\n' for i, bdf in reversed(list(zip(order, bdfs))))
        with patch('inference.llama_lab.subprocess.check_output', return_value=output):
            devices = discover_vulkan_group('fixture', bdfs)
        self.assertEqual(device_argument(devices, {'tensor_split': [8, 8, 4, 4, 2]}),
                         'Vulkan4,Vulkan9,Vulkan2,Vulkan8,Vulkan11')
    def test_stale_mapping_invalid_split_and_cpu_rejection(self):
        output='Vulkan0\t0000:01:00.0\t100\t200\nVulkan0\t0000:04:00.0\t100\t200\n'
        with patch('inference.llama_lab.subprocess.check_output',return_value=output):
            with self.assertRaises(LabError):discover_vulkan_group('fixture',['0000:01:00.0','0000:04:00.0'])
        for config in ({'tensor_split':[1,float('nan')]},{'tensor_split':[1,0]},{'tensor_split':[1,2],'split_mode':'tensor'}):
            with self.assertRaises(ValueError):arguments(config,gpu=True)
        with self.assertRaises(ValueError):arguments({'tensor_split':[1,2]},gpu=False)
