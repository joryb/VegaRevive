"""Acquire pinned Windows wheels and stage an isolated ONNX validation environment."""
import argparse
from hashlib import file_digest
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from urllib.parse import urlsplit
from urllib.request import urlopen

LOCK=Path(__file__).with_name('onnx-lock.json')
ROOT=Path(__file__).resolve().parents[2]


def records():
    rows=json.loads(LOCK.read_text())['packages']
    names=set()
    for row in rows:
        url=urlsplit(row['url']);name=row['filename']
        if (row['name'] in names or Path(name).name!=name or not name.endswith('.whl') or
                url.scheme!='https' or url.hostname!='files.pythonhosted.org' or
                type(row['bytes']) is not int or not 0<row['bytes']<128*1024**2 or
                len(row['sha256'])!=64 or any(c not in '0123456789abcdef' for c in row['sha256'])):
            raise ValueError('invalid pinned wheel lock')
        names.add(row['name'])
    return rows


def verify(path,row):
    if path.is_symlink() or not path.is_file() or path.stat().st_size!=row['bytes']:
        raise ValueError('cached wheel type or length differs')
    with path.open('rb') as handle:
        if file_digest(handle,'sha256').hexdigest()!=row['sha256']:raise ValueError('cached wheel digest differs')


def fetch(cache):
    cache=cache.resolve()
    if cache==ROOT or cache.is_relative_to(ROOT):raise ValueError('cache outside source checkout required')
    cache.mkdir(parents=True,exist_ok=True)
    for row in records():
        path=cache/row['filename']
        if not path.exists():
            if shutil.disk_usage(cache).free<row['bytes']+512*1024**2:raise ValueError('wheel cache disk reserve required')
            with tempfile.TemporaryDirectory(dir=cache) as temporary:
                pending=Path(temporary)/row['filename']
                with urlopen(row['url'],timeout=30) as source,pending.open('xb') as output:
                    if urlsplit(source.geturl()).scheme!='https':raise ValueError('wheel redirect must retain HTTPS')
                    remaining=row['bytes']+1
                    while remaining and (data:=source.read(min(1024**2,remaining))):output.write(data);remaining-=len(data)
                verify(pending,row);os.link(pending,path)
        verify(path,row)
    return {'status':'PASS','scope':'pinned wheel acquisition','files':len(records()),'hardware_certification':'NOT_RUN'}


def stage(cache,destination):
    if os.name!='nt' or sys.version_info[:2]!=(3,12):raise ValueError('Windows x64 CPython3.12 required')
    destination=destination.resolve()
    if destination==ROOT or destination.is_relative_to(ROOT) or destination.exists():raise ValueError('new isolated environment outside source required')
    wheels=[]
    for row in records():path=cache/row['filename'];verify(path,row);wheels.append(str(path.resolve()))
    subprocess.run([sys.executable,'-m','venv',str(destination)],check=True,timeout=60)
    python=destination/'Scripts/python.exe'
    with (destination/'installation.log').open('xb') as log:
        subprocess.run([str(python),'-m','pip','--isolated','--disable-pip-version-check','install','--no-index','--no-deps','--no-compile',*wheels],stdout=log,stderr=subprocess.STDOUT,check=True,timeout=180)
        subprocess.run([str(python),'-m','pip','check'],stdout=log,stderr=subprocess.STDOUT,check=True,timeout=30)
    return {'status':'PASS','scope':'isolated pinned Windows ONNX environment','python':str(python),'gpu_execution':'NOT_RUN'}


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('action',choices=('fetch','stage'));p.add_argument('cache',type=Path);p.add_argument('--destination',type=Path);a=p.parse_args()
    try:
        if a.action=='fetch':result=fetch(a.cache)
        else:
            if a.destination is None:raise ValueError('new destination required')
            result=stage(a.cache,a.destination)
        print(json.dumps(result,indent=2))
    except (OSError,ValueError,subprocess.SubprocessError) as exc:p.exit(2,f'ONNX staging: {exc}\n')


if __name__=='__main__':main()
