"""Opt-in single-device LiteRT-LM worker and loopback chat endpoint."""
import argparse
import hashlib
import hmac
import json
import os
from pathlib import Path
import re
import resource
import sys
import time
from http.server import BaseHTTPRequestHandler, HTTPServer

from vegarevive.__main__ import gpu_workload, monitoring, private, selected_devices, save
from control.thermal import supervise, require_live_supervision
from inference.comfy.models import acquire_pinned

MODELS=json.loads(Path(__file__).with_name('litert-models.json').read_text())


def counters():
    clients={}
    for f in Path('/proc/self/fdinfo').iterdir():
        try:
            fields=dict(line.split(':',1) for line in f.read_text().splitlines() if ':' in line)
        except FileNotFoundError:
            continue
        if 'drm-pdev' in fields:
            pci=fields['drm-pdev'].strip()
            client=fields['drm-client-id'].strip()
            for k,v in fields.items():
                if k in ('drm-engine-gfx','drm-engine-compute') and v.strip().endswith(' ns'):
                    clients[pci,client,k]=int(v.split()[0])
    return clients


def activity(before,after,bdf):
    if any(k[0]!=bdf for k in before.keys() | after.keys()):
        raise ValueError('unexpected DRM device in inference worker')
    delta=sum(v-before[k] for k,v in after.items() if k in before and v>before[k])
    if not delta:
        raise ValueError('no process GPU engine delta on selected PCI device')
    return delta


def check_request(body,a):
    if not isinstance(body,dict) or body.keys()-{'model','messages','stream','max_tokens'}:
        raise ValueError('unsupported request fields')
    if body.get('model')!=a.model or type(body.get('stream',False)) is not bool:
        raise ValueError('unknown model or invalid stream flag')
    m=body.get('messages')
    if not isinstance(m,list) or not m or len(m)>128:
        raise ValueError('expected 1–128 messages')
    for item in m:
        if (not isinstance(item,dict) or set(item)!={'role','content'} or item['role'] not in ('system','user','assistant')
            or not isinstance(item['content'],str) or not item['content'].strip()):
            raise ValueError('expected text messages')
    n=body.get('max_tokens',a.tokens)
    if m[-1]['role']!='user' or type(n)!=int or not 1<=n<=a.tokens:
        raise ValueError('expected final user turn and bounded max_tokens')
    return m,n


def generate(engine,a,body,emit):
    import litert_lm as lm
    messages,limit=check_request(body,a)
    history=[{'role':m['role'],'content':[{'type':'text','text':m['content']}]} for m in messages[:-1]]
    pre=counters() if a.device else {}
    if a.device and {k[0] for k in pre}!={a.device}:
        raise ValueError('no unique selected AMD DRM client before inference')
    chunks=[]
    with engine.create_conversation(messages=history or None,automatic_tool_calling=False,
            sampler_config=lm.SamplerConfig(top_k=1,seed=7),
            thinking_config=lm.ThinkingConfig(a.thinking),max_output_tokens=limit) as c:
        for part in c.send_message_async(messages[-1]['content']):
            if part.get('tool_calls'):
                raise ValueError('tool execution disabled')
            text=str(part)
            if text:
                chunks.append(text)
                emit(text)
        b=c.get_benchmark_info()
        stats={k:getattr(b,k) for k in ('init_time_in_second','time_to_first_token_in_second',
             'last_prefill_token_count','last_prefill_tokens_per_second','last_decode_token_count',
             'last_decode_tokens_per_second')}
    stats.update(backend=a.backend,model=a.model,context=a.context,bdf=a.device,
                 peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
    if a.device:
        stats['drm_engine_delta_ns']=activity(pre,counters(),a.device)
    if not chunks:
        raise ValueError('empty response')
    return ''.join(chunks),stats


def serve(engine,a):
    token=os.environ['VEGA_LITERT_TOKEN']
    if len(token)<32 or not token.isascii():
        raise ValueError('provide a random ASCII bearer token of 32+ characters')

    class Handler(BaseHTTPRequestHandler):
        timeout=15
        def reply(self,code,data):
            raw=json.dumps(data).encode()
            self.send_response(code)
            self.send_header('Content-Type','application/json')
            self.send_header('Content-Length',str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

        def handle_api(self):
            if self.headers.get('Origin') or not hmac.compare_digest(
                    self.headers.get('Authorization','').encode(),('Bearer '+token).encode()):
                return self.reply(403,{})
            if self.command=='GET':
                if self.path=='/health':
                    return self.reply(200,dict(loaded=True,backend=a.backend,bdf=a.device))
                if self.path=='/v1/models':
                    return self.reply(200,dict(object='list',data=[dict(id=a.model,object='model')]))
            if self.command!='POST' or self.path!='/v1/chat/completions':
                return self.reply(404,{})
            streaming=False
            try:
                n=int(self.headers.get('Content-Length','0'))
                if not 0<n<=1048576:
                    raise ValueError('bounded JSON required')
                body=json.loads(self.rfile.read(n))
                check_request(body,a)
                streaming=body.get('stream',False)
                ident='chatcmpl-'+str(time.time_ns())
                def packet(text,finish=None):
                    choice={'index':0,'finish_reason':finish,'delta' if streaming else 'message':
                            {'role':'assistant','content':text}}
                    return dict(id=ident,model=a.model,created=int(time.time()),
                                object='chat.completion.chunk' if streaming else 'chat.completion',choices=[choice])
                def emit(text):
                    if streaming:
                        self.wfile.write(('data: '+json.dumps(packet(text))+'\n\n').encode())
                if streaming:
                    self.send_response(200)
                    self.send_header('Content-Type','text/event-stream')
                    self.end_headers()
                answer,stats=generate(engine,a,body,emit)
                save(a.directory/'latest.json',stats)
                reason='length' if stats['last_decode_token_count']>=body.get('max_tokens',a.tokens) else 'stop'
                if streaming:
                    self.wfile.write(('data: '+json.dumps(packet('',reason))+'\n\ndata: [DONE]\n\n').encode())
                else:
                    self.reply(200,packet(answer,reason))
            except (BrokenPipeError,ConnectionResetError):
                return
            except Exception as exc:
                err={'error':{'message':str(exc)[:500]}}
                if streaming:
                    self.wfile.write(('data: '+json.dumps(err)+'\n\n').encode())
                else:
                    self.reply(400 if isinstance(exc,ValueError) else 500,err)
        do_GET=do_POST=handle_api

    with HTTPServer(('127.0.0.1',a.port),Handler) as server:
        server.serve_forever()


def worker(a,path):
    if a.device:
        require_live_supervision()
    import litert_lm as lm
    backend=lm.Backend.GPU() if a.device else lm.Backend.CPU(thread_count=2)
    with lm.Engine(model_path=str(path),backend=backend,max_num_tokens=a.context,
                   cache_dir=':nocache',enable_benchmark=True) as engine:
        if a.action=='serve':
            return serve(engine,a)
        for index in range(a.repeat):
            answer,stats=generate(engine,a,dict(model=a.model,messages=[dict(role='user',content=a.prompt)]),
                                  lambda x:print(x,end='',flush=True))
            print()
            save(a.directory/f'run-{index}.json',dict(stats,answer=answer,prompt=a.prompt))


def main():
    p=argparse.ArgumentParser()
    p.add_argument('action',choices=['devices','fetch','run','serve'])
    p.add_argument('--backend',choices=['cpu','webgpu'],default='webgpu')
    p.add_argument('--device')
    p.add_argument('--board-state',type=Path)
    p.add_argument('--license-reviewed',action='store_true')
    p.add_argument('--model',choices=MODELS,default='smoke')
    p.add_argument('--models',type=Path,default=Path.home()/'models/litert')
    p.add_argument('--state-dir',type=Path,default=Path(os.environ.get('XDG_STATE_HOME',Path.home()/'.local/state'))/'vegarevive')
    p.add_argument('--context',type=int,default=256)
    p.add_argument('--tokens',type=int,default=12)
    p.add_argument('--repeat',type=int,default=1)
    p.add_argument('--thinking',action='store_true')
    p.add_argument('--port',type=int,default=8794)
    p.add_argument('--prompt',default='What is 2+2? Answer with just the number.')
    p.add_argument('--timeout',type=int,default=600)
    p.add_argument('--ram',type=int,default=4)
    p.add_argument('--worker-dir',type=Path,help=argparse.SUPPRESS)
    a=p.parse_args()
    if a.action=='devices':
        from vegarevive.__main__ import devices
        print(json.dumps(devices(),indent=2))
        return
    source=MODELS[a.model]
    row=source['files'][0]
    path=a.models.absolute()/row['path']
    if a.action=='fetch':
        return print(acquire_pinned(source,a.models,[row['path']],row['bytes'],download_models=True,license_reviewed=a.license_reviewed))
    if not 1<=a.tokens<a.context<=1048576 or not 1<=a.repeat<=10 or a.ram<1:
        p.error('invalid token, repetition or memory budget')
    if (a.backend=='webgpu')!=bool(a.device) or (a.device and not a.board_state):
        p.error('WebGPU requires --device PCI_BDF --board-state DIR, CPU requires neither')
    if not path.is_file() or path.stat().st_size!=row['bytes']:
        p.error('missing or truncated file, fetch the selected model first')
    root=private(a.state_dir)
    a.directory=private(a.worker_dir or root/'litert'/str(time.time_ns()))
    if a.worker_dir:
        require_live_supervision()
        if not a.device or a.directory.parent!=root/'litert':
            p.error('invalid worker directory')
        monitoring([a.board_state],selected_devices(a.device,'vulkan'))
    if not a.worker_dir:
        print(a.directory,flush=True)
    if a.worker_dir or not a.device:
        with path.open('rb') as f:
            if hashlib.file_digest(f,'sha256').hexdigest()!=row['sha256']:
                raise ValueError('model checksum mismatch')
        return worker(a,path)
    if not re.fullmatch(r'[0-9a-f]{4}:[0-9a-f]{2}:[0-9a-f]{2}\.[0-7]',a.device):
        p.error('canonical PCI BDF required')
    cards=selected_devices(a.device,'vulkan')
    if cards[0]['identity']['vendor']!='0x1002' or cards[0]['identity']['device'] not in ('0x6860','0x6861'):
        p.error('stock qualified Vega 10 required')
    sampler,policy=monitoring([a.board_state.absolute()],cards)
    env=dict(os.environ,VK_DRIVER_FILES='/usr/share/vulkan/icd.d/radeon_icd.json',
             DRI_PRIME='pci-'+a.device.replace(':','_').replace('.','_')+'!')
    cmd=[sys.executable,'-m','inference.litert',*sys.argv[1:],'--worker-dir',str(a.directory),
         '--models',str(path.parent),'--state-dir',str(root),'--board-state',str(a.board_state.absolute())]
    with gpu_workload(root,cards):
        result=supervise(cmd,a.timeout,sampler,policy,a.directory,workload_env=env,
                         memory_limit_bytes=a.ram*1024**3,output_limit=4*1024**2)
    save(a.directory/'supervision.json',result)
    if result['status']!='PASS':
        raise SystemExit(result['failure'] or 'worker stopped, inspect stderr.log')
    print((a.directory/'stdout.json').read_text())


if __name__=='__main__':
    try:
        main()
    except Exception as exc:
        raise SystemExit(json.dumps({'error':str(exc)}))
