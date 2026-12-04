import unittest
from inference.configuration import arguments
from control.engine import validate
from test_phase6_engine import spec

class InferenceOptions(unittest.TestCase):
    def test_typed_context_batch_layers_and_explicit_cpu_kv(self):
        result=arguments({'context':2048,'batch':64,'gpu_layers':12,'kv_on_cpu':True,'kv_precision':'f32'},gpu=True)
        self.assertEqual(result[result.index('--ctx-size')+1],'2048')
        self.assertIn('--no-kv-offload',result)
        for config in ({'context':-1},{'batch':True},{'gpu_layers':1},{'kv_precision':'bf16'},{'shell':'cmd'}):
            with self.assertRaises(ValueError):arguments(config,gpu=False)
    def test_named_llama_job_accepts_only_one_explicit_device(self):
        job=spec('llama');job.update(kind='llama-vulkan',model_cache='/controlled/cache',configuration={'context':256})
        self.assertEqual(len(validate(job)),1)
        job['configuration']={'shell':'cmd'}
        with self.assertRaises(ValueError):validate(job)
