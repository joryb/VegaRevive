from copy import deepcopy
import importlib.util
import math
import unittest
from compute.kernel_reference import gemm,rows,dequant_i8
from compute.placement import plan


def devices(count):
    from tests.test_phase7_runtime import devices as entries
    # Prior runtime fixtures use complete explicit synthetic access identities.
    out=entries(1)['devices']
    result=[]
    for i in range(count):
        d=deepcopy(out[0]);d['identity']['bdf']=f'0000:{i+1:02x}:00.0';d['identity']['unique_id']=str(i+1)
        d['access']['bdf']=d['identity']['bdf'];d['access']['identity']['unique_id']=str(i+1)
        d['fingerprint']=str(i+1)*64
        d.update(free_vram_bytes=16*1024**3,link_width=(16,8,4)[i%3],numa_node=0)
        result.append(d)
    return result


def component(name,weight=7):
    return {'name':name,'weights_bytes':weight*1024**3,'activation_bytes':1024**3,
            'workspace_bytes':512*1024**2,'kv_bytes':0,'communication_bytes':1024**3}


class KernelReferences(unittest.TestCase):
    def test_matrix_signed_dequant_and_extreme_activations(self):
        self.assertEqual(gemm([[1,2],[3,4]],[[5,6],[7,8]]),[[19,22],[43,50]])
        self.assertEqual(dequant_i8([[-128,-1,0,127]],[0.5]),[[-64,-0.5,0,63.5]])
        values=rows([[-1000,0,1000]],'softmax')[0]
        self.assertEqual(values,[0,0,1]);self.assertEqual(rows([[-1000]],'silu'),[[-0.0]])
        self.assertAlmostEqual(rows([[3,4]],'rms_norm')[0][0],3/math.sqrt(12.5+1e-5))
        for call in (lambda:gemm([[1]],[[1,2],[3,4]]),lambda:dequant_i8([[128]],[1]),lambda:rows([[float('nan')]],'silu')):
            with self.assertRaises(ValueError):call()


class Placement(unittest.TestCase):
    def test_one_through_four_and_three_card_distribution(self):
        for count in range(1,5):
            result=plan(devices(count),[component(str(i)) for i in range(count)],host_free_bytes=32*1024**3,host_staging_bytes=1024**3)
            self.assertEqual(result['status'],'PASS');self.assertFalse(result['unified_memory'])
            self.assertEqual(len({a['bdf'] for a in result['assignments']}),count)
            for d in result['devices']:self.assertLessEqual(d.get('required_bytes',0),d['free_bytes'])
    def test_accessibility_overcommit_partial_failure_and_no_automatic_pool(self):
        d=devices(3);d[1]['access']['render']['status']='BLOCKED'
        result=plan(d,[component('one'),component('two'),component('three')],host_free_bytes=2*1024**3,host_staging_bytes=1024**3)
        self.assertEqual(result['status'],'BLOCKED')
        self.assertEqual(plan(devices(3),[component('oversized',20)],host_free_bytes=32*1024**3,host_staging_bytes=1024**3)['status'],'BLOCKED')
        self.assertEqual(plan(devices(2),[component('a'),component('b')],host_free_bytes=2*1024**3,host_staging_bytes=1)['status'],'BLOCKED')
        bad=devices(2);bad[1]['identity']['bdf']=bad[0]['identity']['bdf']
        with self.assertRaises(ValueError):plan(bad,[component('a')],host_free_bytes=0,host_staging_bytes=0)
        bad=devices(2);bad[1]['fingerprint']=bad[0]['fingerprint']
        with self.assertRaises(ValueError):plan(bad,[component('a')],host_free_bytes=0,host_staging_bytes=0)


@unittest.skipUnless(importlib.util.find_spec('torch'),'isolated PyTorch environment required')
class TensorExecution(unittest.TestCase):
    def test_scoped_component_timing_cleanup_and_failure(self):
        import torch
        from compute.measure import Components
        layer=torch.nn.Linear(3,2)
        with Components({'text_encoder':layer},'cpu') as timing:
            layer(torch.ones(2,3))
        self.assertEqual(timing.rows[0]['scope'],'CPU_COMPONENT_EXECUTION');self.assertGreaterEqual(timing.rows[0]['seconds'],0)
        self.assertIsNone(timing.rows[0]['peak_vram_bytes']);self.assertFalse(layer._forward_hooks)
        class Broken(torch.nn.Module):
            def forward(self,x):raise RuntimeError('fixture failure')
        bad=Broken()
        with self.assertRaises(RuntimeError):
            with Components({'vae.decoder':bad},'cpu') as failed:bad(torch.ones(1))
        self.assertEqual(failed.rows[0]['status'],'FAIL');self.assertFalse(bad._forward_hooks)
    def test_h3_zero_temporal_reflect_spatial_chunks_and_frame_norm(self):
        import torch
        import torch.nn.functional as F
        from compute.h3_operators import causal_conv3d,frame_group_norm
        torch.set_num_threads(1)
        x=(torch.arange(1*2*7*5*6,dtype=torch.float32).reshape(1,2,7,5,6)%29-14)/31
        weight=(torch.arange(3*2*3*3*3,dtype=torch.float32).reshape(3,2,3,3,3)%17-8)/53;bias=torch.tensor([0.1,0,-0.1])
        expected=F.conv3d(F.pad(F.pad(x,(1,1,1,1,0,0),mode='reflect'),(0,0,0,0,2,0)),weight,bias)
        for chunk in (1,2,3,7,8):
            actual,evidence=causal_conv3d(x,weight,bias,temporal_chunk=chunk,allow_cpu=True)
            torch.testing.assert_close(actual,expected,atol=1e-6,rtol=1e-5)
            self.assertEqual(evidence['temporal_padding'],'zero, front only')
        # No future frames may affect earlier outputs, including chunk boundaries.
        changed=x.clone();changed[:,:,4:]+=100
        actual,_=causal_conv3d(changed,weight,bias,temporal_chunk=3,allow_cpu=True)
        torch.testing.assert_close(actual[:,:,:4],expected[:,:,:4])
        a=torch.tensor([1.5,0.5]);b=torch.tensor([0.25,-0.1])
        norm,_=frame_group_norm(x,a,b,groups=1,allow_cpu=True)
        reference=torch.stack([F.group_norm(x[:,:,i],1,a,b,eps=1e-6) for i in range(7)],dim=2)
        torch.testing.assert_close(norm,reference)
    def test_convrot_orthogonality_noncontiguous_and_quantized_composition(self):
        import torch
        from compute.convrot import rotate,quantized_linear
        torch.set_num_threads(1)
        for group in (4,16,64,256):
            x=(torch.arange(group*6,dtype=torch.float32).reshape(group*2,3).T%31-15)/17
            self.assertFalse(x.is_contiguous())
            rotated=rotate(x,group,allow_cpu=True)
            torch.testing.assert_close(rotate(rotated,group,allow_cpu=True),x,rtol=1e-5,atol=1e-5)
            torch.testing.assert_close(rotated.square().sum(-1),x.square().sum(-1),rtol=1e-5,atol=1e-5)
            q=(torch.arange(group*4).reshape(2,group*2)%255-127).to(torch.int8);scales=torch.tensor([0.125,0.5])
            out,evidence=quantized_linear(x,q,scales,group_size=group,allow_cpu=True,output_chunk=1)
            torch.testing.assert_close(out,rotated@(q.float()*scales[:,None]).T)
            self.assertFalse(evidence['native_int8_acceleration']);self.assertEqual(evidence['model_compatibility'].split(';')[0],'NOT_RUN')
        with self.assertRaises(ValueError):rotate(torch.ones(16),8,allow_cpu=True)
        with self.assertRaises(ValueError):rotate(torch.ones(16))
    def test_pipeline_and_sharded_linear_cpu_reference(self):
        import torch
        from compute.pipeline import Session
        torch.set_num_threads(1)
        x=torch.arange(12,dtype=torch.float32).reshape(3,4)/8
        layer=torch.nn.Linear(4,5,bias=False)
        with torch.no_grad():layer.weight.copy_(torch.arange(20).reshape(5,4)/16)
        modules=[layer,torch.nn.SiLU()];session=Session(cpu_reference=True)
        y,evidence=session.pipeline(modules,x,[0,0],max_transfer_bytes=4096)
        torch.testing.assert_close(y,torch.nn.functional.silu(x@layer.weight.T))
        z,report=session.sharded_linear(x,[layer.weight],max_transfer_bytes=4096)
        torch.testing.assert_close(z,x@layer.weight.T)
        self.assertEqual(evidence['scope'],'CPU_REFERENCE');self.assertEqual(report['hardware_certification'],'NOT_RUN')
        for partitions in (2,3,4):
            session=Session(cpu_reference=True,reference_partitions=partitions)
            shards=list(layer.weight.detach().tensor_split(partitions,dim=0))
            actual,evidence=session.sharded_linear(x,shards,max_transfer_bytes=4096)
            torch.testing.assert_close(actual,x@layer.weight.T)
            self.assertEqual([r['partition'] for r in evidence['events'] if r['kind']=='linear_output_shard'],list(range(partitions)))
    def test_wrong_allocation_nonfinite_and_no_implicit_gpu(self):
        import torch
        from compute.pipeline import Session
        session=Session(cpu_reference=True)
        with self.assertRaises(ValueError):session.pipeline([torch.nn.Identity()],torch.ones(2),[1],max_transfer_bytes=4096)
        with self.assertRaises(ValueError):session.pipeline([torch.nn.Identity()],torch.tensor([float('nan')]),[0],max_transfer_bytes=4096)
        with self.assertRaises(ValueError):session.transfer(torch.ones(10),torch.device('cpu'),max_bytes=1)
        with self.assertRaises(ValueError):Session([{'bdf':'0000:01:00.0','hip_index':0}])


if __name__=='__main__':unittest.main()
