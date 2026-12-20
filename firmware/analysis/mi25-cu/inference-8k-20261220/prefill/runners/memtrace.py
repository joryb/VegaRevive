import time,sys
from pathlib import Path as P
import json,subprocess
d=P(sys.argv[1]); pid=subprocess.check_output(['pgrep','-x','llama-server'],text=True).strip()
pr=P('/proc')/pid
with (d/'memory.jsonl').open('x') as dst:
 while pr.exists() and not (d/'report.json').exists():
  row={'t':time.monotonic()}
  for f in (pr/'fdinfo').glob('*'):
   try:
    a=dict(l.split(':',1) for l in f.read_text().splitlines() if l.startswith('drm-'))
    if 'drm-pdev' not in a:continue
    slot=a['drm-pdev'].strip()
    path=P('/sys/bus/pci/devices')/slot
    row[slot]={k:int(v.strip().split()[0])/1024 for k,v in a.items() if k.startswith('drm-memory-')}
    for k in ['vram_used','gtt_used']:
     row[slot][k]=round(int((path/('mem_info_'+k)).read_text())/2**20,1)
   except OSError:pass
  print(json.dumps(row),file=dst,flush=True)
  time.sleep(2)
