"""Bounded, weight-free CPU ComfyUI API workflow; no GPU/model qualification."""
from hashlib import sha256
import json
import os
from pathlib import Path
import signal
import socket
import subprocess
import time
from urllib.request import Request,build_opener,ProxyHandler
from urllib.error import URLError


def run(python, source, output, *, timeout=60):
    python=Path(python).absolute();source=Path(source).absolute();output=Path(output).absolute()
    if output.exists() or output.is_symlink() or not 10<=timeout<=120:raise ValueError('new output and bounded timeout required')
    from .planner import lock
    commit=next(r['commit'] for r in lock()['repositories'] if r['repository']=='Comfy-Org/ComfyUI')
    manifest=json.loads((source/'VEGAREVIVE-SOURCE.json').read_text())
    if manifest['commit']!=commit:raise ValueError('pinned staged ComfyUI source required')
    for name in ('main.py','nodes.py','comfy/cli_args.py'):
        if sha256((source/name).read_bytes()).hexdigest()!=manifest['files'][name]:raise ValueError('source changed: '+name)
    output.mkdir(mode=0o700)
    for name in ('frontend','user','output','temp','models'):(output/name).mkdir()
    with socket.socket() as sock:sock.bind(('127.0.0.1',0));port=sock.getsockname()[1]
    command=[str(python),str(source/'main.py'),'--cpu','--offline','--disable-all-custom-nodes','--disable-api-nodes',
             '--disable-auto-launch','--listen','127.0.0.1','--port',str(port)]
    for flag,directory in (('front-end-root','frontend'),('user-directory','user'),('output-directory','output'),('temp-directory','temp'),('models-directory','models')):
        command+=['--'+flag,str(output/directory)]
    env={k:v for k,v in os.environ.items() if not k.startswith(('HSA_OVERRIDE','HIP_VISIBLE','CUDA_VISIBLE','ROCR_VISIBLE','PYTHONPATH'))}
    env.update(HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1',OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',PYTHONNOUSERSITE='1')
    opener=build_opener(ProxyHandler({}))
    def request(route,body=None):
        req=Request(f'http://127.0.0.1:{port}'+route,data=None if body is None else json.dumps(body).encode(),headers={'Content-Type':'application/json'})
        with opener.open(req,timeout=2) as response:return json.loads(response.read(8*1024**2))
    started=time.monotonic();report=None
    with (output/'startup.log').open('xb') as log:
        process=subprocess.Popen(command,stdout=log,stderr=subprocess.STDOUT,env=env,start_new_session=True)
        try:
            while time.monotonic()-started<timeout:
                if process.poll() is not None:raise RuntimeError('ComfyUI exited before readiness; see startup.log')
                try:stats=request('/system_stats');break
                except (OSError,URLError,ValueError):time.sleep(.1)
            else:raise RuntimeError('ComfyUI startup timeout')
            if stats.get('devices') and any(d.get('type')!='cpu' for d in stats['devices']):raise ValueError('CPU fixture must report only CPU execution')
            prompt={'1':{'class_type':'EmptyImage','inputs':{'width':64,'height':64,'batch_size':1,'color':0x204060}},
                    '2':{'class_type':'SaveImage','inputs':{'images':['1',0],'filename_prefix':'VegaRevive_CPU_reference'}}}
            prompt_id=request('/prompt',{'prompt':prompt,'client_id':'VegaRevive-weight-free-reference'})['prompt_id']
            while time.monotonic()-started<timeout:
                history=request('/history/'+prompt_id)
                if prompt_id in history:break
                if process.poll() is not None:raise RuntimeError('ComfyUI exited during workflow')
                time.sleep(.1)
            else:raise RuntimeError('ComfyUI workflow timeout')
            result=history[prompt_id]
            if result.get('status',{}).get('status_str')!='success':raise RuntimeError('weight-free workflow failed')
            images=list((output/'output').glob('VegaRevive_CPU_reference*.png'))
            if len(images)!=1:raise ValueError('exactly one saved CPU fixture image required')
            # Inspect output with the staged environment, avoiding a host Pillow dependency.
            check='from PIL import Image;import sys;im=Image.open(sys.argv[1]);assert im.size==(64,64);assert im.mode=="RGB";assert all(p==(32,64,96) for p in im.getdata())'
            subprocess.run([str(python),'-c',check,str(images[0])],check=True,timeout=10,env=env)
            report={'status':'PASS','scope':'CPU_WORKFLOW_EXECUTION','comfy_commit':commit,'system_stats':stats,
                    'workflow':prompt,'history':result,'pixels_checked':4096,'image_sha256':sha256(images[0].read_bytes()).hexdigest(),
                    'gpu_execution':'NOT_RUN','model_inference':'NOT_RUN','weights_downloaded':False,
                    'optional_frontend_and_sample_media':'not installed in headless profile','command':command}
        finally:
            if process.poll() is None:
                os.killpg(process.pid,signal.SIGTERM)
                try:process.wait(timeout=3)
                except subprocess.TimeoutExpired:os.killpg(process.pid,signal.SIGKILL);process.wait(timeout=3)
            if report is None:
                (output/'result.json').write_text(json.dumps({'status':'FAIL','scope':'CPU_WORKFLOW_EXECUTION','command':command,'gpu_execution':'NOT_RUN'},indent=2)+'\n')
    (output/'result.json').write_text(json.dumps(report,indent=2)+'\n')
    return report
