import unittest
try:import torch
except ImportError:torch=None
from compute.quantized import linear

@unittest.skipUnless(torch is not None,'isolated Torch candidate required for actual quantization reference execution')
class RowQuantization(unittest.TestCase):
    def test_chunked_noncontiguous_fp32_reference(self):
        torch.set_num_threads(1)
        x=torch.arange(30,dtype=torch.float32).reshape(5,6).t()
        q=torch.arange(35,dtype=torch.int8).reshape(7,5)-16
        scale=torch.arange(1,8,dtype=torch.float32)/16
        expected=x@(q.float()*scale[:,None]).t()
        for chunk in (1,3,8):
            result,evidence=linear(x,q,scale,output_chunk=chunk,allow_cpu=True)
            torch.testing.assert_close(result,expected)
            self.assertFalse(evidence['native_int8_acceleration'])
            self.assertEqual(evidence['hardware_certification'],'NOT_RUN')
    def test_dtype_device_invalid_scales_and_cpu_fallback_are_explicit(self):
        x=torch.ones(2,3);q=torch.ones(4,3,dtype=torch.int8);scale=torch.ones(4)
        with self.assertRaises(ValueError):linear(x,q,scale)
        for scales in (scale*float('nan'),scale*0,scale.to(torch.float16)):
            with self.assertRaises(ValueError):linear(x,q,scales,allow_cpu=True)
        with self.assertRaises(ValueError):linear(x.bfloat16(),q,scale,allow_cpu=True)
        with self.assertRaises(ValueError):linear(x,q,scale,output_chunk=0,allow_cpu=True)
