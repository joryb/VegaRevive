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
cmd=[sys.executable,str(root/'batch3070_worker.py'),str(out),*args]
r=supervise(cmd,2900,g.sample,g,out,canceled=canceled,poll_s=.1,workload_env=env,output_limit=1024*1024)
r.pop('recent_samples',None)
(out/'report.json').write_text(json.dumps(r))
print(stage,r['status'],r['failure'],r['result'],r['cleanup'],flush=True)
sys.exit(0 if r['status']=='PASS' and r['cleanup']['status']=='PASS' and not g.monitor.sample() and not g.peer.sample() else 1)
