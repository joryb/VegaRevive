from pathlib import Path as P
import sys,os,subprocess as sp,time,signal
base=P(__file__).resolve().parent
trial=base/sys.argv[1]
trial.mkdir(mode=0o700)
(trial/'barrier').mkdir()
jobs=[]
try:
 for i in ('0','1'):
  jobs.append(sp.Popen([sys.executable,str(base/'guard.py'),str(trial/i),'gpt',i,'1','parallel','-b','32','-ngl','18','-t','5','-tb','5']))
 while any(p.poll()==None for p in jobs):
  if any(p.returncode not in (None,0) for p in jobs):raise RuntimeError('one job failed')
  time.sleep(.05)
 assert all(p.returncode==0 for p in jobs)
finally:
 for p in jobs:
  if p.poll()==None:p.terminate()
 for p in jobs:p.wait()
