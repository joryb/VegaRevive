"""Pinned optional ComfyUI environments layered over the existing TheRock lab.

The base is read-only. Download, stage and removal are explicit operations; no
host drivers, model weights or production runtime activation are performed.
"""
import argparse
from hashlib import file_digest
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
from urllib.parse import urlsplit
from urllib.request import urlopen
from zipfile import ZipFile
from sdk.manager import path_check

HERE=Path(__file__).resolve().parent
RESERVE=1024**3
MARKER='VegaRevive optional Python environment v1'


def digest(path):
    with path.open('rb') as h:return file_digest(h,'sha256').hexdigest()


def specification(profile):
    spec=json.loads((HERE/'environment-lock.json').read_text())
    if profile not in ('headless-api','full') or spec.get('schema')!=1:raise ValueError('known environment profile required')
    from sdk.manager import ROOT
    if digest(ROOT/spec['base_lock'])!=spec['base_lock_sha256']:raise ValueError('pinned TheRock base lock changed')
    rows=[r for r in spec['packages'] if profile in r['profiles']]
    if not rows or len({r['name'] for r in rows})!=len(rows) or len({r['file'] for r in rows})!=len(rows):raise ValueError('duplicate or empty package lock')
    for r in rows:
        if not re.fullmatch(r'[\w.+-]+\.whl',r['file'],re.ASCII) or not re.fullmatch('[a-f0-9]{64}',r['sha256']) or type(r['bytes']) is not int or not 0<r['bytes']<256*1024**2:
            raise ValueError('invalid pinned wheel record')
        origin(r['url'])
    return spec,rows


def origin(url):
    u=urlsplit(url)
    if u.scheme!='https' or u.hostname not in ('nightly.repo.amd.com','files.pythonhosted.org') or u.username or u.password:
        raise ValueError('approved HTTPS wheel origin required')


def wheel(path,row):
    if path.is_symlink() or not path.is_file() or path.stat().st_size!=row['bytes'] or digest(path)!=row['sha256']:
        raise ValueError('wheel bytes or SHA-256 differ: '+row['name'])
    with ZipFile(path) as z:
        total=0;seen=set()
        for entry in z.infolist():
            from pathlib import PurePosixPath
            name=PurePosixPath(entry.filename)
            if name.is_absolute() or '..' in name.parts or '\\' in entry.filename or ':' in entry.filename or entry.filename in seen or (entry.external_attr>>16)&0o170000==0o120000:
                raise ValueError('unsafe wheel member')
            seen.add(entry.filename);total+=entry.file_size
            if total>1024**3 or len(seen)>50000:raise ValueError('wheel expands beyond bounded staging')
    return total


def plan(profile,cache):
    _,rows=specification(profile);cache=path_check(cache);cached=[];missing=[];expanded=0
    for r in rows:
        p=cache/r['file']
        if p.exists():expanded+=wheel(p,r);cached.append(r['name'])
        else:missing.append(r['name'])
    return {'status':'BLOCKED' if missing else 'PASS','scope':'STATIC_PACKAGE_PLAN','profile':profile,
            'download_bytes':sum(r['bytes'] for r in rows),'cached':cached,'missing':missing,
            'expanded_bytes':expanded if not missing else None,'disk_reserve_bytes':RESERVE,
            'production_activation':'BLOCKED','gpu_execution':'NOT_RUN','model_downloads':False}


def fetch(profile,cache):
    _,rows=specification(profile);cache=path_check(cache);cache.mkdir(mode=0o700,parents=True,exist_ok=True)
    for row in rows:
        p=cache/row['file']
        if p.exists():wheel(p,row);continue
        if shutil.disk_usage(cache).free<row['bytes']+RESERVE:raise ValueError('download disk reserve unavailable')
        with tempfile.TemporaryDirectory(dir=cache) as tmp:
            candidate=Path(tmp)/row['file']
            with urlopen(row['url'],timeout=30) as source,candidate.open('xb') as out:
                origin(source.geturl());remaining=row['bytes']+1
                while remaining and (data:=source.read(min(1024**2,remaining))):out.write(data);remaining-=len(data)
            wheel(candidate,row);candidate.rename(p)
    return plan(profile,cache)


def inventory(directory):
    result={}
    for p in sorted(directory.rglob('*')):
        name=p.relative_to(directory).as_posix()
        if name in ('VEGAREVIVE-ENV.json','lock'):continue
        if p.is_symlink():result[name]={'link':os.readlink(p)}
        elif p.is_file():result[name]={'sha256':digest(p)}
    return result


def stage(profile,cache,base,destination):
    spec,rows=specification(profile);cache=path_check(cache);destination=path_check(destination);base=path_check(base)
    if any('\n' in str(p) or '\r' in str(p) for p in (base,destination,cache)):raise ValueError('control characters in environment paths are prohibited')
    if destination.exists():raise ValueError('new isolated environment directory required')
    expanded=sum(wheel(cache/r['file'],r) for r in rows)
    if shutil.disk_usage(destination.parent).free<expanded+RESERVE:raise ValueError('expanded wheels and disk reserve do not fit')
    script="import json,sys,site,importlib.metadata as m;print(json.dumps({'prefix':sys.prefix,'site':site.getsitepackages()[0],'torch':m.version('torch')}))"
    info=json.loads(subprocess.check_output([str(base/'bin/python'),'-I','-c',script],text=True,timeout=15))
    if Path(info['prefix']).resolve()!=base.resolve() or not Path(info['site']).is_relative_to(base) or info['torch']!=spec['torch_version']:raise ValueError('pinned isolated TheRock base required')
    destination.mkdir(mode=0o700)
    subprocess.run([sys.executable,'-m','venv','--without-pip',str(destination)],check=True,timeout=30)
    marker={'marker':MARKER,'status':'STAGING','profile':profile,'base':str(base),'base_torch':info['torch'],
            'lock_sha256':digest(HERE/'environment-lock.json'),'production_activation':'BLOCKED','gpu_execution':'NOT_RUN'}
    target=destination/'VEGAREVIVE-ENV.json';target.write_text(json.dumps(marker,indent=2)+'\n')
    try:
        site=next(destination.glob('lib/python*/site-packages'))
        (site/'therock-base.pth').write_text(info['site']+'\n')
        requirements=destination/'requirements.lock'
        requirements.write_text(''.join((cache/r['file']).as_uri()+' --hash=sha256:'+r['sha256']+'\n' for r in rows))
        with (destination/'install.log').open('xb') as log:
            subprocess.run([sys.executable,'-m','pip','--python',str(destination/'bin/python'),'install','--no-index','--no-deps','--no-cache-dir',
                            '--require-hashes','-r',str(requirements)],stdout=log,stderr=subprocess.STDOUT,check=True,timeout=300)
        marker['status']='STAGED_EXPERIMENTAL'
    except Exception:
        marker['status']='FAILED';raise
    finally:
        marker['files']=inventory(destination);target.write_text(json.dumps(marker,indent=2)+'\n')
    return verify(destination)


def verify(directory):
    directory=path_check(directory);p=directory/'VEGAREVIVE-ENV.json'
    if directory.stat().st_uid!=os.geteuid() or directory.stat().st_mode&0o077:raise ValueError('owned private environment directory required')
    if p.is_symlink() or p.stat().st_size>8*1024**2:raise ValueError('bounded owned environment receipt required')
    marker=json.loads(p.read_text())
    if marker.get('marker')!=MARKER or inventory(directory)!=marker.get('files'):raise ValueError('environment modified or contains untracked files; preserve for inspection')
    return {'status':'PASS','scope':'ENVIRONMENT_BYTE_INTEGRITY','staging_status':marker['status'],
            'base_integrity':'version checked at staging; verify the separate base laboratory before deployment',
            'production_activation':'BLOCKED','gpu_execution':'NOT_RUN'}


def remove(directory):
    directory=path_check(directory)
    if not (directory/'VEGAREVIVE-ENV.json').is_file():raise ValueError('owned environment receipt required; removal does not initialize directories')
    from control.trial import lock
    with lock(directory):
        verify(directory)
        # Only the explicitly owned unchanged tree is removed. The base is external.
        shutil.rmtree(directory)
    return {'status':'PASS','scope':'ISOLATED_ENVIRONMENT_REMOVAL','base_modified':False}


def main():
    p=argparse.ArgumentParser(description=__doc__);s=p.add_subparsers(dest='action',required=True)
    for name in ('plan','fetch','stage'):
        c=s.add_parser(name);c.add_argument('--profile',choices=('full','headless-api'),default='headless-api');c.add_argument('--cache',type=Path,required=True)
        if name=='stage':c.add_argument('--base',type=Path,required=True);c.add_argument('--destination',type=Path,required=True)
    for name in ('verify','remove'):s.add_parser(name).add_argument('directory',type=Path)
    a=p.parse_args()
    try:
        if a.action=='stage':result=stage(a.profile,a.cache,a.base,a.destination)
        elif a.action in ('verify','remove'):result=(verify if a.action=='verify' else remove)(a.directory)
        else:result=(plan if a.action=='plan' else fetch)(a.profile,a.cache)
        print(json.dumps(result,indent=2))
    except (OSError,ValueError,KeyError,subprocess.SubprocessError) as exc:p.exit(2,f'Comfy environment: {exc}\n')


if __name__=='__main__':main()
