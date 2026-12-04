"""Bounded loopback ComfyUI job observations and generated media validation.

HTTP observation cannot establish component device placement or numerical
correctness. Physical job launch belongs inside the attended supervisor.
"""
from hashlib import file_digest
import ipaddress
import json
from pathlib import Path
import re
import subprocess
from time import monotonic,sleep
from urllib.parse import urlsplit
from urllib.request import Request,build_opener,ProxyHandler


def endpoint(url):
    parsed=urlsplit(url)
    if parsed.scheme!='http' or parsed.username or parsed.password or parsed.path not in ('','/') or parsed.query or parsed.fragment:
        raise ValueError('plain local ComfyUI endpoint required')
    if parsed.hostname not in ('127.0.0.1','localhost') or not parsed.port or not 1024<=parsed.port<=65535:
        raise ValueError('explicit loopback port required')
    return url.rstrip('/')


def request(base,path,body=None):
    base=endpoint(base)
    if not re.fullmatch(r'/(system_stats|history/[a-zA-Z0-9_-]{1,64}|prompt|queue|interrupt)',path):raise ValueError('unknown ComfyUI API route')
    data=None if body is None else json.dumps(body,allow_nan=False).encode()
    req=Request(base+path,data=data,headers={'Content-Type':'application/json'})
    with build_opener(ProxyHandler({})).open(req,timeout=5) as response:
        if urlsplit(response.geturl()).netloc!=urlsplit(base).netloc:raise ValueError('ComfyUI redirected outside the selected server')
        raw=response.read(4*1024**2+1)
    if len(raw)>4*1024**2:raise ValueError('API response exceeded bounds')
    return json.loads(raw)


def observe(base,prompt_id,*,timeout=60,poll=.2):
    endpoint(base)
    if not isinstance(prompt_id,str) or not re.fullmatch(r'[a-zA-Z0-9_-]{1,64}',prompt_id):raise ValueError('bounded prompt identifier required')
    if type(timeout) not in (int,float) or not 0<timeout<=86400 or type(poll) not in (int,float) or not .01<=poll<=5:raise ValueError('bounded observation timings required')
    start=monotonic();samples=[];history=None
    while monotonic()-start<timeout:
        value=request(base,'/history/'+prompt_id)
        if prompt_id in value:
            history=value[prompt_id];break
        if len(samples)<4096:
            samples.append({'seconds':monotonic()-start,'system_stats':request(base,'/system_stats')})
        sleep(poll)
    if history is None:
        return {'status':'BLOCKED','reason':'observation timed out; no external workload was interrupted','prompt_id':prompt_id,
                'scope':'read_only_external_job_observation','hardware_certification':'NOT_RUN'}
    status=history.get('status',{})
    if status.get('completed') is not True or status.get('status_str')!='success':
        return {'status':'BLOCKED','reason':'job failed or is incomplete','history':history,'hardware_certification':'NOT_RUN'}
    return {'status':'IMPLEMENTED_UNVERIFIED','scope':'ComfyUI history observation; execution backend unverified','prompt_id':prompt_id,
            'observed_seconds':monotonic()-start,'history':history,'samples':samples,'component_times':None,
            'component_time_reason':'History lacks reliable per-component timing; no denoising or VAE timing inferred.',
            'numerical_correctness':'NOT_RUN','hardware_certification':'NOT_RUN'}


def media(path,*,width,height,frames,fps=24):
    path=Path(path)
    if path.is_symlink() or not path.is_file():raise ValueError('regular generated media file required')
    command=['ffprobe','-v','error','-show_streams','-show_format','-of','json',str(path.resolve())]
    result=subprocess.run(command,capture_output=True,timeout=20,check=True)
    if len(result.stdout)>1024**2:raise ValueError('media metadata exceeded bounds')
    data=json.loads(result.stdout);video=[s for s in data.get('streams',[]) if s.get('codec_type')=='video'];audio=[s for s in data.get('streams',[]) if s.get('codec_type')=='audio']
    if len(video)!=1 or len(audio)!=1 or audio[0].get('channels')!=2:raise ValueError('one video and native stereo audio stream required')
    if (video[0].get('width'),video[0].get('height'))!=(width,height):raise ValueError('generated video geometry differs')
    ratio=video[0].get('avg_frame_rate','').split('/')
    if len(ratio)!=2 or not all(re.fullmatch(r'[0-9]{1,9}',v) for v in ratio) or int(ratio[1])==0 or abs(int(ratio[0])/int(ratio[1])-fps)>.001:
        raise ValueError('frame rate differs from the benchmark')
    if video[0].get('nb_frames')!=str(frames):raise ValueError('frame count is missing or differs; no duration-only substitution')
    duration=float(data.get('format',{}).get('duration','nan'))
    if not abs(duration-frames/fps)<=.1:raise ValueError('audio/video duration differs')
    subprocess.run(['ffmpeg','-v','error','-xerror','-err_detect','explode','-i',str(path.resolve()),'-f','null','-'],capture_output=True,timeout=300,check=True)
    with path.open('rb') as handle:digest=file_digest(handle,'sha256').hexdigest()
    return {'status':'VERIFIED','scope':'container and complete decode integrity only','sha256':digest,'bytes':path.stat().st_size,
            'width':width,'height':height,'frames':frames,'fps':fps,'stereo_audio':True,'semantic_quality':'NOT_RUN',
            'model_numerical_correctness':'NOT_RUN','execution_device':'UNVERIFIED'}
