from pathlib import Path
import sys,json,statistics as st
for name in sys.argv[1:]:
 d=Path(name)
 print(name)
 if (d/'report.json').exists():
  r=json.loads((d/'report.json').read_text())
  print(r['status'],r['failure'],r['result'])
 rows=list(map(json.loads,(d/'03.jsonl').read_text().splitlines()))
 for i in ('03','06'):
  print(i,'peak C',*[max(x[i][k] for x in rows)/1000 for k in range(3)],'W',max(x[i][3] for x in rows)/1e6,'MiB',round(max(x[i+'mem'] for x in rows)/1048576))
 if (d/'events').exists():
  ev={n:float(t) for t,n in (l.split() for l in (d/'events').read_text().splitlines())}
  for k in ['short','long','chat']:
   if k not in ev:continue
   part=[r for r in rows if ev[k]<r['t']<ev.get(k+'-end',1e20)]
   if not part:continue
   for i in ('03','06'):
    print(k,i,'mean W',round(st.mean(x[i][3] for x in part)/1e6,1),'busy',round(st.mean(x[i][5] for x in part),1),'median MHz',st.median(x[i+'clocks'][0] for x in part)/1e6)
