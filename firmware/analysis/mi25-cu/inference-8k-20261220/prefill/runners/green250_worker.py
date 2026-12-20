import urllib.request as u,subprocess as sp,socket,sys,time,json,os,re
from pathlib import Path as P
root=P(__file__).resolve().parent
out,kind,device,ub,profile,*extra=sys.argv[1:]
out=P(out)
limit=int(os.environ['VR_CTX'])
test_limit=int(os.environ.get('VR_TEST_TOKENS',limit))
batch=int(os.environ['VR_BATCH'])
assert 1<=int(ub)<=batch<=limit and 2048<=test_limit<=limit
assert limit in (16384,32768,65536) and profile=='lookup' and kind=='q4' and device=='1'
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
  mapping={int(i):dev for i,dev in re.findall(r'layer\s+(\d+) assigned to device (CPU|Vulkan[01])',log)}
  assert all(mapping[i]==('CPU' if i<14 else 'Vulkan1') for i in range(40))
  assert re.search(r'tensor output\.weight .*buffer type overridden to Vulkan_Host',log)
  result['blocks']=dict(cpu=14,green=26)
  for field,n in [('n_batch',batch),('n_ubatch',int(ub))]:
   values=re.findall(r'llama_context: '+field+r'\s+= (\d+)',log)
   assert values and int(values[-1])==n,(field,values,n)
   result[field]=n
  if profile in ('lookup','longlookup'):
   import random
   rng=random.Random(8129+test_limit)
   rows=['Item %04d: %06d.'%(i,rng.randrange(100000,999999)) for i in range(5000)]
   target=test_limit//32
   def request(n):
    return dict(messages=[dict(role='user',content='This is a library inventory. Find the six-digit code of item '+str(target).zfill(4)+' in the following records.\n'+'\n'.join(rows[:n])+'\nReturn only the six-digit code of item '+str(target).zfill(4)+'.')],temperature=0,seed=42,max_tokens=256,stream=False)
   lo,hi=1,len(rows)
   while lo<hi:
    n=(lo+hi+1)//2
    msg=call('apply-template',request(n))['prompt']
    cnt=len(call('tokenize',dict(content=msg,add_special=True,parse_special=True))['tokens'])
    if cnt>test_limit-320:hi=n-1
    else:lo=n
   assert lo>target
   result['target']=target
   result['retrieval_fraction']=target/lo
   mark('lookup')
   chat=call('v1/chat/completions',request(lo))
   mark('lookup-end')
   result['answer']=chat['choices'][0]['message'].get('content')
   result['expected']=rows[target][-7:-1]
   result['records']=lo
   result['usage']=chat['usage']
   result['timings']=chat.get('timings',{})
   result['correct']=(result['answer'] or '').strip()==result['expected']
  if profile not in ('longonly','parallel','lookup','longlookup'):
   mark('chat')
   chat=call('v1/chat/completions',dict(messages=[dict(role='user',content='Reply with only the integer result of 17 plus 25.')],temperature=0,max_tokens=192,stream=False))
   result['answer']=chat['choices'][0]['message'].get('content')
   mark('chat-end')
  print(json.dumps(result),flush=True)
  assert test_limit-360<=result['usage']['prompt_tokens']<=test_limit-256
  assert result['usage']['total_tokens']<=limit and not result['timings'].get('cache_n',0)
  assert result['correct']
 finally:
  if p.poll()==None:p.terminate()
  try:p.wait(6)
  except sp.TimeoutExpired:p.kill();p.wait()
