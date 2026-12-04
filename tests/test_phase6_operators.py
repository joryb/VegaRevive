"""Explicit CPU references for memory-bounded eager paths; never GPU evidence."""
import unittest
from compute.operators import capabilities, run

try:
    import torch
except ImportError:
    torch=None


class OperatorDeclaration(unittest.TestCase):
    def test_new_operators_remain_physically_unqualified(self):
        for name in ('chunked_attention','chunked_causal_conv3d','conv2d','conv3d'):
            self.assertEqual(capabilities()[name]['native_gpu_execution'],'NOT_RUN')
            self.assertEqual(capabilities()[name]['fallback'],'none')


@unittest.skipUnless(torch is not None,'isolated Torch candidate required for actual operator execution')
class ChunkedInference(unittest.TestCase):
    def setUp(self):torch.set_num_threads(1)

    def test_grouped_attention_chunks_preserve_global_causality_and_cache_offset(self):
        for dtype in (torch.float16,torch.float32):
            q=torch.arange(4*7*3,dtype=dtype).reshape(1,4,7,3)/30
            k=q[:,:2].clone();v=k+1
            for causal,offset,length in ((True,0,7),(False,0,7),(True,5,2)):
                query=q[:,:,:length]
                keys=k.repeat_interleave(2,dim=1).float();values=v.repeat_interleave(2,dim=1).float()
                scores=query.float()@keys.transpose(-1,-2)/(3**0.5)
                if causal:
                    mask=torch.arange(7)[None,:]>torch.arange(offset,offset+length)[:,None]
                    scores.masked_fill_(mask,-float('inf'))
                expected=(scores.softmax(-1)@values).to(dtype)
                for chunk in (1,2,3,8):
                    actual,evidence=run('chunked_attention',query,k,v,query_chunk=chunk,query_offset=offset,causal=causal,allow_cpu=True)
                    torch.testing.assert_close(actual,expected)
                    self.assertEqual(evidence['backend'],'cpu-eager')
                    self.assertFalse(evidence['fallback'])

    def test_temporal_chunks_match_whole_causal_convolution_at_every_boundary(self):
        for dtype in (torch.float16,torch.float32):
            x=torch.arange(1*2*7*4*4,dtype=dtype).reshape(1,2,7,4,4)/50
            weights=torch.arange(2*2*3*3*3,dtype=dtype).reshape(2,2,3,3,3)/100
            bias=torch.zeros(2,dtype=dtype)
            expected,_=run('causal_conv3d',x,weights,bias,allow_cpu=True)
            for chunk in (1,2,4,8):
                actual,_=run('chunked_causal_conv3d',x,weights,bias,temporal_chunk=chunk,allow_cpu=True)
                torch.testing.assert_close(actual,expected)

    def test_invalid_precision_dimensions_gradients_and_shapes_fail(self):
        q=torch.ones(1,2,3,4)
        with self.assertRaisesRegex(ValueError,'chunk'):
            run('chunked_attention',q,q,q,query_chunk=0,allow_cpu=True)
        with self.assertRaisesRegex(ValueError,'offset'):
            run('chunked_attention',q,q,q,query_offset=2,allow_cpu=True)
        with self.assertRaisesRegex(ValueError,'gradients'):
            run('chunked_attention',q.requires_grad_(),q,q,allow_cpu=True)
        with self.assertRaisesRegex(ValueError,'precision'):
            run('chunked_attention',q.bfloat16(),q.bfloat16(),q.bfloat16(),allow_cpu=True)
        with self.assertRaisesRegex(ValueError,'dimensions'):
            run('chunked_attention',torch.zeros(1,2,0,4),q,q,allow_cpu=True)

    def test_nan_propagation_and_native_eager_convolutions(self):
        q=torch.ones(1,2,3,4);q[0,0,0,0]=float('nan')
        actual,_=run('chunked_attention',q,q,q,allow_cpu=True)
        self.assertTrue(torch.isnan(actual[0,0]).any())
        for name,dims in (('conv2d',2),('conv3d',3)):
            shape=(1,1)+((2,)*dims)
            actual,_=run(name,torch.ones(shape),torch.ones(shape),torch.zeros(1),allow_cpu=True)
            self.assertEqual(actual.item(),2**dims)
