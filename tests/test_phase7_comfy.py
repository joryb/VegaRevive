from copy import deepcopy
from hashlib import sha256
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from inference.comfy.planner import plan,workflow,lock
from inference.comfy.models import acquire
from inference.comfy.benchmark import endpoint,observe,media


def spec(count=2,ram=128):
    return {'width':608,'height':352,'frames':39,'steps':20,'seed':1,'prompt':'A slow moving cloud, wind in stereo.',
            'gpus':[{'bdf':f'0000:{i+1:02x}:00.0','free_bytes':16*1024**3,'link_width':[16,8,4][i%3],'numa_node':0} for i in range(count)],
            'host_ram_bytes':ram*1024**3,'host_live_weight_bytes':6*1024**3,'max_live_device_weight_bytes':6*1024**3,
            'device_reserve_bytes':1024**3,'activation_workspace_bytes':2*1024**3,'attention_query_chunk':64,'checkpoint':'int8','cpu_offload':True}

class H3Integration(unittest.TestCase):
    def test_memory_profiles_never_certify_gpu_execution(self):
        for count in (1,2,3,4,6,8):
            result=plan(spec(count))
            self.assertEqual(len(result['devices']),count)
            self.assertFalse(result['unified_vram']);self.assertEqual(result['execution'],'NOT_RUN')
            self.assertEqual(result['status'],'BLOCKED')
        self.assertEqual(plan(spec(ram=32))['memory_estimate'],'ESTIMATE_EXCEEDS')
        self.assertEqual(plan(spec(ram=256))['memory_estimate'],'ESTIMATE_FITS')
        full=spec();full['cpu_offload']=False
        self.assertEqual(plan(full)['memory_estimate'],'ESTIMATE_EXCEEDS')

    def test_frame_grid_workflow_native_audio_and_no_accelerator(self):
        config=spec();config['frames']=40
        self.assertEqual(plan(config)['effective_frames'],56)
        graph=workflow(config)['workflow']
        self.assertIn('23',graph);self.assertEqual(graph['23']['class_type'],'VAEDecodeAudio')
        self.assertEqual(graph['91']['inputs']['audio'],['23',0])
        self.assertEqual(graph['9']['inputs']['steps'],20)
        self.assertNotIn('nvfp4',graph['13']['inputs']['clip_name'])
        self.assertFalse(any('Turbo' in row['class_type'] or 'FastLoader' in row['class_type'] for row in graph.values()))
        for key,value in [('width',33),('checkpoint','fp8'),('cpu_offload','yes')]:
            bad=spec();bad[key]=value
            with self.assertRaises(ValueError):plan(bad)
        bad=spec();bad['gpus'][1]['bdf']=bad['gpus'][0]['bdf']
        with self.assertRaises(ValueError):plan(bad)

    def test_opt_in_hash_budget_and_no_mass_download(self):
        payload=b'fixture weights';record={'repository':'fixture/model','commit':'0'*40,'files':[{'path':'vae/a.safetensors','bytes':len(payload),'sha256':sha256(payload).hexdigest()}]}
        with tempfile.TemporaryDirectory() as t,patch('inference.comfy.models.lock',return_value={'model':record}):
            root=Path(t)/'models'
            with self.assertRaises(ValueError):acquire(root,['vae/a.safetensors'])
            self.assertFalse(root.exists())
            with self.assertRaises(ValueError):acquire(root,['vae/a.safetensors'],download_models=True,license_reviewed=True,budget_bytes=1)
            response=io.BytesIO(payload);response.geturl=lambda:'https://huggingface.co/fixture';response.status=200
            with patch('inference.comfy.models.urlopen',return_value=response):
                result=acquire(root,['vae/a.safetensors'],download_models=True,license_reviewed=True,budget_bytes=100)
            self.assertEqual(result['status'],'VERIFIED');self.assertEqual(result['model_execution'],'NOT_RUN')
            (root/'vae/a.safetensors').write_bytes(b'corrupt')
            with self.assertRaises(ValueError):acquire(root,['vae/a.safetensors'],download_models=True,license_reviewed=True,budget_bytes=100)

    def test_loopback_job_observation_does_not_claim_hardware_or_interrupt_other_jobs(self):
        for url in ('http://example.com:8188','http://127.0.0.1:8188/a','https://localhost:8188','http://u:p@localhost:8188'):
            with self.assertRaises(ValueError):endpoint(url)
        history={'owned':{'status':{'completed':True,'status_str':'success'},'outputs':{}}}
        with patch('inference.comfy.benchmark.request',return_value=history):
            result=observe('http://127.0.0.1:8188','owned',timeout=1)
        self.assertEqual(result['hardware_certification'],'NOT_RUN');self.assertIsNone(result['component_times'])

    def test_pinned_upstream_and_licensing_boundaries(self):
        source=lock();self.assertEqual(len(source['repositories']),6)
        self.assertEqual(len(source['model']['commit']),40)
        self.assertIn('US',source['model']['excluded_territories'])
        for row in source['repositories']:
            self.assertEqual(len(row['commit']),40)
        self.assertFalse(source['model']['weights_downloaded'])

class ModelCacheSafety(unittest.TestCase):
    @unittest.skipUnless(__import__('os').name=='posix','POSIX symlink fixture; Windows acquisition contracts run separately')
    def test_nested_cache_symlink_cannot_redirect_a_download(self):
        payload=b'data';record={'repository':'fixture/model','commit':'0'*40,'files':[{'path':'vae/a.safetensors','bytes':4,'sha256':sha256(payload).hexdigest()}]}
        with tempfile.TemporaryDirectory() as t,patch('inference.comfy.models.lock',return_value={'model':record}):
            root=Path(t)/'models';root.mkdir();outside=Path(t)/'outside';outside.mkdir();(root/'vae').symlink_to(outside,target_is_directory=True)
            with patch('inference.comfy.models.urlopen') as network:
                with self.assertRaises(ValueError):acquire(root,['vae/a.safetensors'],download_models=True,license_reviewed=True,budget_bytes=4)
                network.assert_not_called()
            self.assertEqual(list(outside.iterdir()),[])

class SourceArchiveSafety(unittest.TestCase):
    def test_malformed_or_linked_source_archive_cannot_escape_or_publish(self):
        import tarfile
        from inference.comfy.source import stage
        commit='a'*40
        for suffix,kind in (('../escape','file'),('main.py','symlink'),('main.py','duplicate')):
            with tempfile.TemporaryDirectory() as temporary:
                root=Path(temporary);archive=root/'source.tar.gz';destination=root/'staged'
                with tarfile.open(archive,'w:gz') as handle:
                    item=tarfile.TarInfo('ComfyUI-'+commit+'/'+suffix)
                    if kind=='symlink':item.type=tarfile.SYMTYPE;item.linkname='/outside'
                    else:item.size=1
                    handle.addfile(item,None if kind=='symlink' else io.BytesIO(b'x'))
                    if kind=='duplicate':handle.addfile(item,io.BytesIO(b'x'))
                raw=archive.read_bytes();manifest={'comfy_source_archive':{'bytes':len(raw),'sha256':sha256(raw).hexdigest()},'repositories':[{'repository':'Comfy-Org/ComfyUI','commit':commit}]}
                with patch('inference.comfy.source.lock',return_value=manifest):
                    with self.assertRaises(ValueError):stage(archive,destination)
                self.assertFalse(destination.exists());self.assertFalse((root/'escape').exists())
