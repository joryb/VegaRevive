"""Create local ComfyUI shot files from a CSV. No jobs are submitted."""
import csv,json,sys,uuid,re
from pathlib import Path
root=Path(__file__).resolve().parents[1]/'user/default/workflows'
template=(root/'MiniMax-H3-T2V.json').read_text()
with open(sys.argv[1],encoding='utf-8-sig',newline='') as f:
 for row in csv.DictReader(f):
  shot=row['shot']
  if not re.fullmatch('[A-Za-z0-9_-]+',shot):raise ValueError(shot)
  seconds=int(row['seconds'])
  if seconds not in (5,14,15):raise ValueError(seconds)
  d=json.loads(template)
  d['id']=str(uuid.uuid4())
  group=d['definitions']['subgraphs'][0]
  for node in d['nodes']:
   v=node['widgets_values']
   if node['type']=='SaveVideo':v[0]='video/Episode01/'+shot
   if node['type']=='ResolutionSelector':v[1]=0.2
   if node['type']==group['id']:
    assert v[3]==5 and v[12]==8
    v[0]=row['prompt']
    v[3]=seconds
    v[4]=int(row['seed'])
    v[9]=True
  for node in group['nodes']:
   if node['id']==131:node['widgets_values'][0]=row['prompt']
   if node['id']==133:node['widgets_values'][0]=seconds
   if node['id']==139:node['widgets_values'][0]=True
   if node['id']==138:node['widgets_values'][0]=8
   if node['id']==129:node['widgets_values'][0]=int(row['seed'])
  with (root/('H3-'+shot+'.json')).open('x') as out:json.dump(d,out,ensure_ascii=False,indent=2)
  print(shot,seconds*24+(5-seconds*24)%17)
