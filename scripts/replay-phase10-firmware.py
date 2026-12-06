#!/usr/bin/env python3
"""Reproduce Phase10 read-only ROM reports in a new external directory."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from firmware.coverage import integrity,umc_trace
from rocm.lab import ensure_outside_repo

p=argparse.ArgumentParser(description=__doc__)
p.add_argument('--wx',type=Path,required=True);p.add_argument('--mi25',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
a=p.parse_args()
try:
    output=ensure_outside_repo(a.output.absolute())
    if output.exists() or any(x.is_symlink() for x in (output,*output.parents)):raise ValueError('new external output required')
    reports={}
    for label,file in [('wx9100',a.wx),('mi25',a.mi25)]:
        if file.is_symlink() or not file.is_file() or not 512<=file.stat().st_size<=2*1024**2:raise ValueError('bounded regular reference ROM required')
        raw=file.read_bytes()
        reports[label+'-integrity.json']=integrity(raw)
        reports[label+'-umc-trace.json']=umc_trace(raw)
    output.mkdir(mode=0o700)
    for name,report in reports.items():(output/name).write_text(json.dumps(report,indent=2,allow_nan=False)+'\n')
    print(json.dumps({'status':'PASS','scope':'OFFLINE_ROM_ANALYSIS','physical_execution':'NOT_RUN',
        'files':{name:sha256((output/name).read_bytes()).hexdigest() for name in sorted(reports)}},indent=2))
except (OSError,ValueError) as error:p.exit(2,f'Firmware replay: {error}\n')
