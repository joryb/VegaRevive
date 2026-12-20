#!/usr/bin/env python3
"""Run the guarded Qwen 4K/256 throughput sweep on this MI25 workstation."""
import csv, os, sys, json, subprocess, tempfile
from pathlib import Path as P
root = P(__file__).resolve().parent
os.chdir(root)
if not __debug__:
    sys.exit("Run without Python optimization")
if len(sys.argv)==1:
    for key in ('GGML_VK_DISABLE_GRAPH_REPLAY','GGML_VK_DISABLE_ASYNC','PYTHONOPTIMIZE'):
        os.environ.pop(key,None)
    os.environ.update(PYTHONPATH=str((root/'../kernel-155/exp-tree').resolve()),
                      VR_CTX='65536',VR_TEST_TOKENS='4352',VR_BATCH='256')
    folder=P(tempfile.mkdtemp(prefix='sweep3268-',dir=root))
    table=folder/'results.csv'
    print(table,flush=True)
    stopped=False
    with table.open('x',newline='') as f:
        writer=csv.writer(f)
        writer.writerow(['ub','status','prompt_tokens','generated','prefill_tps','generation_tps','brown_peak_W','green_peak_W'])
        for ub in (24,):
            d=folder/str(ub)
            if stopped or (root/'STOP').exists() or subprocess.run(['pgrep','-x','llama-server'],stdout=subprocess.DEVNULL).returncode!=1 or subprocess.call(['systemctl','is-active','--quiet','vr-wathai']):
                stopped=True
                writer.writerow([ub,'SKIPPED']+['']*6)
                continue
            rc=subprocess.call([sys.executable,__file__,'guard',str(d),'q4','01',str(ub),'lookup','-ts','129,281','-ot','^output.*=CPU'])
            stopped=rc!=0
            samples=d/'03.jsonl'
            rows=[json.loads(line) for line in samples.read_text().splitlines()] if samples.exists() else []
            watts=[max(row[k][3] for row in rows)/1e6 if rows else '' for k in ('03','06')]
            metrics=['']*4
            if not stopped:
                t=json.loads((d/'report.json').read_text())['result']['timings']
                metrics=[t['prompt_n'],t['predicted_n'],round(t['prompt_per_second'],2),round(t['predicted_per_second'],2)]
            writer.writerow([ub,'STOPPED' if stopped else 'PASS',*metrics,*watts])
            f.flush()
    print(table.read_text())
    sys.exit(int(stopped))
mode=sys.argv.pop(1)
if mode=='guard':
    from pathlib import Path as P
    import time,sys,signal,json,threading,concurrent.futures,subprocess
    from control.thermal import supervise,KernelFaultMonitor,ControlError
    root=P(__file__).resolve().parent
    import os
    stage,*args=sys.argv[1:]
    out=root/stage
    out.mkdir(mode=0o700)
    stop=threading.Event()
    for sig in [signal.SIGINT,signal.SIGTERM]:signal.signal(sig,lambda *_:stop.set())
    def canceled():return stop.is_set() or (root/'STOP').exists()
    fan,=[p.parent for p in P('/sys/class/hwmon').glob('*/name') if p.read_text().strip()=='nct6791']
    def val(h,n):return int((h/n).read_text())
    spec={'03':(1,110),'06':(0,260)}
    def addr(slot):return '0000:'+slot+':00.0'
    dev={i:P('/sys/bus/pci/devices')/addr(i) for i in spec}
    hw={i:next((p/'hwmon').glob('hwmon*')) for i,p in dev.items()}
    class Guard:
     maximum_age_s=2
     def __init__(self,i):
      self.peer=KernelFaultMonitor(addr("06"),execute=lambda cmd,**kw:subprocess.run(["-k" if x=="--kernel" else x for x in cmd],**kw))
      self.monitor=KernelFaultMonitor(addr(i),execute=lambda cmd,**kw:subprocess.run(["-k" if x=="--kernel" else x for x in cmd],**kw))
      self.next=0
      self.file=(out/(i+'.jsonl')).open('x')
     def sample(self):
      now=time.monotonic()
      r=dict(t=now,rpm=val(fan,'fan4_input'),mode=val(fan,'pwm4_enable'),pwm=val(fan,'pwm4'),faults=[])
      for i,p in dev.items():
       h=hw[i]
       if (h/'name').read_text().strip()!='amdgpu' or (p/'driver').resolve().name!='amdgpu' or [(h/f'temp{n}_label').read_text().strip() for n in (1,2,3)]!=['edge','junction','mem']:raise ControlError('device changed')
       r[i]=[val(h,n) for n in ('temp1_input','temp2_input','temp3_input','power1_input','power1_cap')]+[val(p,'gpu_busy_percent')]
       r[i+'mem']=val(p,'mem_info_vram_used')
       r[i+'clocks']=[val(h,n) for n in ('freq1_input','freq2_input','in0_input')]
       if (p/'power_dpm_force_performance_level').read_text().strip()!='auto':raise ControlError('DPM changed')
      if now>=self.next:
       r['faults']=self.monitor.sample()+self.peer.sample()
       if subprocess.check_output(['systemctl','is-active','vr-wathai'],timeout=1).strip()!=b'active':raise ControlError('fan service')
       self.next=now+.8
      print(json.dumps(r),file=self.file,flush=True)
      return r
     def check(self,r,now):
      if now-r['t']>1 or r['faults'] or r['rpm']<2000 or r['mode']!=1 or not 89<=r['pwm']<=255:raise ControlError(str(r))
      for i,(_,cap) in spec.items():
       a,b,c,w,m,u=r[i]
       if i=="03" and w>=108000000:raise ControlError("108W study stop "+str(r))
       if w >= {"03":108000000,"06":250000000}[i]:raise ControlError("batch sweep near-limit stop "+i+" "+str(r))
       if not (1000<=min(a,b,c) and max(a,b,c)<70000 and 0<=w<=m==cap*1000000 and 0<=u<=100):raise ControlError(str(r))
      return r

    env=dict(os.environ,LD_LIBRARY_PATH=str(root/'runtime'),VK_DRIVER_FILES='/usr/share/vulkan/icd.d/radeon_icd.json')
    g=Guard('03')
    cmd=[sys.executable,__file__,'worker',str(out),*args]
    r=supervise(cmd,2900,g.sample,g,out,canceled=canceled,poll_s=.1,workload_env=env,output_limit=1024*1024)
    r.pop('recent_samples',None)
    (out/'report.json').write_text(json.dumps(r))
    print(stage,r['status'],r['failure'],r['result'],r['cleanup'],flush=True)
    sys.exit(0 if r['status']=='PASS' and r['cleanup']['status']=='PASS' and not g.monitor.sample() and not g.peer.sample() else 1)
assert mode=='worker'
import urllib.request as u,subprocess as sp,socket,sys,time,json,os,re
from pathlib import Path as P
root=P(__file__).resolve().parent
out,kind,device,ub,profile,*extra=sys.argv[1:]
out=P(out)
limit=int(os.environ['VR_CTX'])
test_limit=int(os.environ.get('VR_TEST_TOKENS',limit))
batch=int(os.environ['VR_BATCH'])
assert 1<=int(ub)<=batch<=limit and 2048<=test_limit<=limit
assert limit in (16384,32768,65536) and profile=='lookup' and kind=='q4' and device=='01'
if os.getppid()!=int(os.environ['VEGAREVIVE_WATCHDOG_PID']):raise SystemExit(2)
model={'tiny':root.parent/'inference/qwen/model.gguf','gpt':root/'gpt.gguf','q4':next(root.glob('Qwen4*00001-of-00003.gguf'))}[kind]
if kind!='tiny':
 for f in ([model] if kind=='gpt' else list(root.glob('Qwen4*gguf'))):
  assert P(str(f)+'.verified').is_file()
with socket.socket() as sock:
 sock.bind(('127.0.0.1',0));port=sock.getsockname()[1]
devices=','.join('Vulkan'+x for x in device)
argv=[str(root/'runtime/llama-server'),'-m',str(model),'-dev',devices,'-c',str(limit),'-np','1','-ub',ub,'-b',str(batch),'-t','8','-tb','12','--host','127.0.0.1','--port',str(port),'--no-warmup','--no-webui','--no-mmproj','--no-context-shift','-cram','0','-sm','layer' if len(device)>1 else 'none','-fitt','768']
if len(device)>1 and '-ts' not in extra:argv+=['-ts','1,1']
os.environ['LLAMA_API_KEY']=os.urandom(20).hex()
argv+=['-lv','5']+extra
(out/'args.json').write_text(json.dumps(argv))
def call(route,data=None,timeout=2600):
 r=u.Request('http://127.0.0.1:'+str(port)+'/'+route,data=json.dumps(data).encode() if data!=None else None,headers={'Authorization':'Bearer '+os.environ['LLAMA_API_KEY'],'Content-Type':'application/json'})
 try:
  with u.urlopen(r,timeout=timeout) as f:return json.load(f)
 except u.HTTPError as e:
  if e.code!=503:print(e.read()[:500],file=sys.stderr)
  raise
def mark(event):
 with (out/'events').open('a') as f:print(time.monotonic(),event,file=f)
with (out/'server.log').open('x') as f:
 mark('loading')
 p=sp.Popen(argv,stdout=f,stderr=sp.STDOUT)
 try:
  for _ in range(1800):
   if p.poll()!=None:raise RuntimeError(p.returncode)
   try:call('health',timeout=.5);break
   except OSError:time.sleep(.15)
  else:raise TimeoutError()
  mark('ready')
  props=call('props')
  ctx=props['default_generation_settings']['n_ctx']
  assert ctx==limit,ctx
  log=(out/'server.log').read_text()
  for dev in devices.split(','):
   pci={'Vulkan0':'0000:03:00.0','Vulkan1':'0000:06:00.0'}[dev]
   assert any(('using device '+dev+' ') in l and pci in l for l in log.splitlines()),pci
   assert any(dev in l and 'model buffer' in l and re.search(r'[1-9]',l.split('=')[-1]) for l in log.splitlines()),dev
  if len(device)==1:
   assert 'using device Vulkan'+str(1-int(device))+' ' not in log
  result={'context':ctx,'devices':devices}
  mapping={int(i):dev for i,dev in re.findall(r'layer\s+(\d+) assigned to device (Vulkan[01])',log)}
  assert all(mapping[i]==('Vulkan0' if i<13 else 'Vulkan1') for i in range(40))
  assert re.search(r'tensor output\.weight .*buffer type overridden to Vulkan_Host',log)
  result['blocks']=[13,27]
  for field,n in [('n_batch',batch),('n_ubatch',int(ub))]:
   values=re.findall(r'llama_context: '+field+r'\s+= (\d+)',log)
   assert values and int(values[-1])==n,(field,values,n)
   result[field]=n
  import random, hashlib
  rng=random.Random(8129+4352)
  rows=['Item %04d: %06d.'%(i,rng.randrange(100000,999999)) for i in range(248)]
  content='This is a library inventory. Find the six-digit code of item 0136 in the following records.\n'+'\n'.join(rows)+'\nReturn only the six-digit code of item 0136.'
  msg=call('apply-template',dict(messages=[dict(role='user',content=content)]))['prompt']
  tokens=call('tokenize',dict(content=msg,add_special=True,parse_special=True))['tokens']
  assert len(tokens)==4028,len(tokens)
  digest=hashlib.sha256(json.dumps(tokens).encode()).hexdigest()
  ref=out.parent/'prompt.sha256'
  assert digest=='e753d54a736988bf8e3b2ae4d6e14d55336f1384c8a49e7f78316f4e6850965c'
  ref.write_text(digest)
  assert digest==ref.read_text()
  mark('start')
  reply=call('completion',dict(prompt=tokens,n_predict=256,ignore_eos=True,cache_prompt=False,temperature=0,seed=42))
  mark('end')
  t=reply['timings']
  assert t['prompt_n']==4028 and t['predicted_n']==256 and t['cache_n']==0,t
  result.update(timings=t,prompt_sha256=digest)
  print(json.dumps(result),flush=True)
 finally:
  if p.poll()==None:p.terminate()
  try:p.wait(6)
  except sp.TimeoutExpired:p.kill();p.wait()
