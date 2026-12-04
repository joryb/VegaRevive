from copy import deepcopy
import unittest
from unittest.mock import patch
from inference.configuration import arguments,device_argument
from inference.llama_lab import discover_vulkan_group
from rocm.lab import LabError


class MultiVulkan(unittest.TestCase):
    def test_noncontiguous_names_and_layer_split_arguments(self):
        output='Vulkan3\t0000:04:00.0\t100\t200\nVulkan0\t0000:01:00.0\t100\t200\n'
        with patch('inference.llama_lab.subprocess.check_output',return_value=output):
            selected=discover_vulkan_group('fixture',['0000:01:00.0','0000:04:00.0'])
        config={'tensor_split':[1,2],'split_mode':'layer','context':512,'kv_on_cpu':True}
        self.assertEqual(device_argument(selected,config),'Vulkan0,Vulkan3')
        argv=arguments(config,gpu=True);self.assertIn('--no-kv-offload',argv);self.assertEqual(argv[-4:],['--split-mode','layer','--tensor-split','1,2'])
        with self.assertRaises(ValueError):device_argument(selected,{'tensor_split':[1,2,3]})
        with self.assertRaises(ValueError):device_argument([selected[0],selected[0]],config)
    def test_stale_mapping_invalid_split_and_cpu_rejection(self):
        output='Vulkan0\t0000:01:00.0\t100\t200\nVulkan0\t0000:04:00.0\t100\t200\n'
        with patch('inference.llama_lab.subprocess.check_output',return_value=output):
            with self.assertRaises(LabError):discover_vulkan_group('fixture',['0000:01:00.0','0000:04:00.0'])
        for config in ({'tensor_split':[1,float('nan')]},{'tensor_split':[1,0]},{'tensor_split':[1,2],'split_mode':'tensor'}):
            with self.assertRaises(ValueError):arguments(config,gpu=True)
        with self.assertRaises(ValueError):arguments({'tensor_split':[1,2]},gpu=False)
