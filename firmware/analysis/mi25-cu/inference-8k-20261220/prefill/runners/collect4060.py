from pathlib import Path as P
from statistics import mean,median
import json,sys,re
def collect(d):
 r=json.loads((d/'report.json').read_text())
 start=None
 events={key:float(ts) for ts,key in (ln.split() for ln in (d/'events').read_text().splitlines())}
 rows=list(map(json.loads,(d/'03.jsonl').read_text().splitlines()))
 log=(d/'server.log').read_text()
 def stats(rows):
  if not rows:return {}
  s={}
  for i in ('03','06'):
   s[i]=dict(peak_C=[max(x[i][k] for x in rows)/1e3 for k in range(3)],peak_W=max(x[i][3] for x in rows)/1e6,mean_W=round(mean(x[i][3] for x in rows)/1e6,2),peak_MiB=round(max(x[i+'mem'] for x in rows)/2**20,1),median_MHz=median(x[i+'clocks'][0] for x in rows)/1e6,busy_pct=round(mean(x[i][5] for x in rows),1))
  s['samples']=len(rows)
  s['rpm']=[min(x['rpm'] for x in rows),max(x['rpm'] for x in rows)]
  return s
 phases={}
 for name in ['short','long','lookup','chat']:
  if name not in events:continue
  lo,hi=events[name],events.get(name+'-end',rows[-1]['t'])
  phases[name]=stats([v for v in rows if lo<=v['t']<=hi])
  if (d/(name+'.json')).exists():
   response=json.loads((d/(name+'.json')).read_text())
   phases[name]['timings']=response['timings']
   phases[name]['truncated']=response['truncated']
 argv=json.loads((d/'args.json').read_text())
 opts={k:argv[len(argv)-argv[::-1].index(k)] for k in ('-dev','-c','-np','-ub','-b','-t','-tb','-ngl','-sm','-ts','-fitt','-ncmoe') if k in argv}
 buffers={}
 for typ,val in re.findall(r'(\S+) model buffer size =\s+([\d.]+) MiB',log):
  buffers[typ]=round(buffers.get(typ,0)+float(val),2)
 return dict(status=r['status'],cleanup=r['cleanup']['status'],name=str(d),options=opts,offload=re.findall(r'offloaded (\d+/\d+) layers',log),buffers_MiB=buffers,result=r.get('result'),peaks_and_means=stats(rows),phases=phases)
data=[collect(P(n)) for n in sys.argv[1:]]
P('measurements-4060.json').write_text(json.dumps(data,indent=2)+'\n')
for d in data:print(d['name'],d['offload'],d['status'],d['buffers_MiB'])
