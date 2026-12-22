import subprocess as s,time,sys,signal,os
from pathlib import Path as P
fan,=[p.parent for p in P('/sys/class/hwmon').glob('*/name') if p.read_text().strip()=='nct6791']
def read(p,n):return int((p/n).read_text())
def check():
 rpm=read(fan,'fan4_input')
 if rpm<2000 or read(fan,'pwm4_enable')!=1 or read(fan,'pwm4')<89:raise RuntimeError('fan')
 row=[time.time(),rpm]
 for slot,limit,cap in [('03',109,110),('06',250,200)]:
  d=P('/sys/bus/pci/devices/0000:'+slot+':00.0')
  h,=(d/'hwmon').glob('hwmon*')
  ts=[read(h,f'temp{i}_input') for i in (1,2,3)]
  w=read(h,'power1_input')
  row.extend([w/1e6,max(ts)/1000,read(d,'mem_info_vram_used')//1048576])
  if not (1000<=min(ts)<=max(ts)<70000 and 0<=w<limit*10**6 and read(h,'power1_cap')==cap*10**6):raise RuntimeError(row)
 print(*row,file=log,flush=True)
log=open('episode-tools/thermal200.log','a')
check()
p=s.Popen(['./episode-tools/start-vega','--port','8190','--disable-pinned-memory','--disable-async-offload','--cache-none']+sys.argv[1:])
try:
 while p.poll() is None:
  check()
  time.sleep(.15)
finally:
 if p.poll() is None:
  p.kill()
  p.wait()
sys.exit(p.returncode)
