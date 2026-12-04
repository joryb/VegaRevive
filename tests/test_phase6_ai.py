"""Local model validation, memory plans and streamed LLM failure cases."""
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import io
import json
import tempfile
import unittest
from unittest.mock import patch
from compute.model_qualification import validate,snapshot
from inference.models import plan
from inference.benchmark import benchmark,Blocked,stream_completion


def image_spec():
    return {'pipeline':'sd15','precision':'float16','width':64,'height':64,'frames':1,'steps':2,'seed':1,'prompt':'fixture',
            'memory_budget_bytes':1024**3,'host_budget_bytes':2*1024**3,
            'expected_versions':{'torch':'explicit-version','diffusers':'explicit-version'},'files':{'model_index.json':'0'*64}}


class ModelQualification(unittest.TestCase):
    def test_snapshot_binds_all_files_and_rejects_executable_and_changed_weights(self):
        with tempfile.TemporaryDirectory() as base:
            path=Path(base);raw=json.dumps({'_class_name':'StableDiffusionPipeline'}).encode();(path/'model_index.json').write_bytes(raw)
            spec=image_spec();spec['files']['model_index.json']=sha256(raw).hexdigest()
            self.assertEqual(snapshot(path,spec)['model_execution'],'NOT_RUN')
            (path/'unbound.py').write_text('print("never executed")')
            with self.assertRaisesRegex(ValueError,'unbound'):snapshot(path,spec)
            (path/'unbound.py').unlink();(path/'model_index.json').write_bytes(raw+b' ')
            with self.assertRaisesRegex(ValueError,'SHA'):snapshot(path,spec)

    def test_dtype_geometry_and_path_budgets_fail_before_model_load(self):
        for key,value in [('precision','bfloat16'),('precision','float8'),('width',65),('frames',2),('steps',0)]:
            spec=image_spec();spec[key]=value
            with self.assertRaises(ValueError):validate(spec)
        spec=image_spec();spec['files']['../outside']='a'*64
        with self.assertRaises(ValueError):validate(spec)
        spec=image_spec();spec.update(pipeline='ltx-video',frames=8)
        with self.assertRaisesRegex(ValueError,'8n'):validate(spec)

    def test_layer_memory_is_per_card_and_all_layers_must_be_unique(self):
        spec={'family':'qwen','context_tokens':128,'batch':1,'kv_heads':2,'head_dimension':8,'kv_precision':'float16',
              'layer_weight_bytes':[1000]*4,'devices':[{'bdf':'0000:03:00.0','layers':[0,1],'free_bytes':100000,
                'workspace_bytes':0,'reserve_bytes':1,'nonlayer_weight_bytes':0},
                {'bdf':'0000:04:00.0','layers':[2,3],'free_bytes':100,'workspace_bytes':0,'reserve_bytes':1,'nonlayer_weight_bytes':0}]}
        result=plan(spec);self.assertFalse(result['unified_memory']);self.assertEqual(result['status'],'ESTIMATE_EXCEEDS')
        spec['devices'][1]['layers']=[1,2]
        with self.assertRaises(ValueError):plan(spec)

    def test_unqualified_hip_backend_does_not_fall_back_to_cpu(self):
        with self.assertRaises(Blocked):benchmark(Path('/none'),Path('/none'),Path('/none'),backend='hip',bdf='0000:03:00.0')

    def test_stream_checks_tokens_and_positive_timings(self):
        terminal={'stop':True,'tokens_predicted':8,'timings':{'prompt_ms':1,'predicted_ms':1,'prompt_per_second':1,'predicted_per_second':1,'predicted_n':8,'prompt_n':1}}
        def body(end):return b'data: '+json.dumps({'content':'fixture','tokens':list(range(8))}).encode()+b'\n\ndata: '+json.dumps(end).encode()+b'\n\n'
        opener=type('Opener',(),{'open':lambda self,*a,**k:io.BytesIO(body(terminal))})()
        with patch('inference.benchmark.build_opener',return_value=opener):
            result=stream_completion(1,'SYNTHETIC',{},list(range(8)));self.assertEqual(result['numerical_correctness'],'PASS')
        terminal['timings']['predicted_ms']=float('nan')
        with patch('inference.benchmark.build_opener',return_value=opener),self.assertRaises(ValueError):
            stream_completion(1,'SYNTHETIC',{},list(range(8)))
