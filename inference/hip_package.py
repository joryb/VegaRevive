"""Package VegaRevive's compiled MIT llama HIP binaries, excluding ROCm libraries.

The optional archive requires a separately staged matching runtime and physical
qualification. Verification checks content integrity, never hardware authority.
"""
import argparse
import gzip
from hashlib import sha256,file_digest
import io
import json
from pathlib import Path
import re
import shutil
import subprocess
import tarfile
import tempfile
import os
from rocm.lab import LabError,ensure_outside_repo,hash_file
from rocm.inventory import linked_library
from sdk.bundle import safe_name,add

NAMES={'llama-cli','llama-bench','llama-server','libllama-cli-impl.so','libllama-bench-impl.so',
       'libllama-server-impl.so','libllama-common.so.1','libllama.so.1','libggml.so.1',
       'libggml-base.so.1','libggml-cpu.so.1','libggml-hip.so.1','libmtmd.so.1'}
EXECUTABLES={'llama-cli','llama-bench','llama-server'}
LIMIT=512*1024**2
MANIFEST='HIP-ARTIFACTS.json'
ROOT=Path(__file__).resolve().parents[1]


def verify(path):
    found={};total=0;manifest=None;members=0
    with tarfile.open(path,'r:gz') as archive:
        for item in archive:
            members+=1
            if members>1024:raise LabError('HIP artifact member count exceeds budget')
            if not safe_name(item.name) or not item.isfile() or item.name in found or not 0<=item.size<=LIMIT or item.mode not in (0o644,0o755):raise LabError('unsafe HIP artifact member')
            total+=item.size
            if total>LIMIT:raise LabError('HIP artifact size budget exceeded')
            stream=archive.extractfile(item)
            if item.name==MANIFEST:
                if manifest is not None or item.size>1024**2:raise LabError('duplicate/oversized HIP manifest')
                manifest=json.load(stream)
            else:found[item.name]={'path':item.name,'bytes':item.size,'mode':item.mode,'sha256':file_digest(stream,'sha256').hexdigest()}
    if not isinstance(manifest,dict) or type(manifest.get('schema')) is not int or manifest['schema']!=1 or manifest.get('hardware_execution')!='NOT_RUN' or manifest.get('production_qualified') is not False:raise LabError('unqualified experimental HIP artifact manifest required')
    listed=manifest.get('files',[])
    if not isinstance(listed,list) or not listed or any(not isinstance(r,dict) or set(r)!={'path','bytes','mode','sha256'} or not isinstance(r['path'],str) or type(r['bytes']) is not int or type(r['mode']) is not int or not isinstance(r['sha256'],str) or not re.fullmatch('[a-f0-9]{64}',r['sha256']) for r in listed):raise LabError('invalid HIP artifact file manifest')
    if len(listed)!=len(found) or {r['path']:r for r in listed}!=found:raise LabError('HIP artifact contents differ from manifest')
    return manifest


def package(source,build,output):
    source=ensure_outside_repo(source);build=ensure_outside_repo(build);output=ensure_outside_repo(output)
    expected=json.loads((ROOT/'inference/model-lock.json').read_text())['llama_commit']
    if subprocess.check_output(['git','-C',str(source),'rev-parse','HEAD'],text=True).strip()!=expected or subprocess.check_output(['git','-C',str(source),'status','--porcelain']):raise LabError('clean pinned upstream source required')
    if not (source/'LICENSE').read_text().startswith('MIT License\n'):raise LabError('upstream redistribution notice differs')
    binary=(build/'bin').resolve();selected={}
    for name in sorted(NAMES):
        path=(binary/name).resolve()
        if not path.is_relative_to(binary) or not path.is_file():raise LabError('missing or escaping compiled HIP artifact: '+name)
        selected['bin/'+name]=path
    audit=linked_library(selected['bin/libggml-hip.so.1'])
    if not audit['all_native_gfx900']:raise LabError('linked HIP library is not exclusively native gfx900')
    selected['licenses/llama.cpp-LICENSE']=source/'LICENSE'
    for notice in sorted((source/'licenses').iterdir()):
        if notice.is_file() and not notice.is_symlink():selected['licenses/upstream/'+notice.name]=notice
    if shutil.disk_usage(output.parent).free<LIMIT+1024**3:raise LabError('HIP artifact destination reserve insufficient')
    entries=[]
    with tempfile.TemporaryDirectory(dir=output.parent) as t:
        candidate=Path(t)/'hip.tar.gz'
        with candidate.open('xb') as out,gzip.GzipFile(filename='',mode='wb',fileobj=out,mtime=0) as gz,tarfile.open(fileobj=gz,mode='w|') as archive:
            total=0
            for name,path in sorted(selected.items()):
                total+=path.stat().st_size
                if total>LIMIT:raise LabError('compiled HIP artifacts exceed512MiB raw budget')
                data=path.read_bytes();mode=0o755 if Path(name).name in EXECUTABLES else 0o644
                entries.append({'path':name,'bytes':len(data),'sha256':sha256(data).hexdigest(),'mode':mode});add(archive,name,data,mode)
            manifest={'schema':1,'scope':'EXPERIMENTAL_NATIVE_HIP_BUILD_ARTIFACTS','source_commit':expected,
                      'files':entries,'linked_gfx900_objects':len(audit['code_objects']),'linked_library_sha256':audit['file_sha256'],
                      'hardware_execution':'NOT_RUN','production_qualified':False,'runtime_included':False,
                      'runtime_requirement':'Matching isolated TheRock10.1.0a20260823 core/libraries acquired separately; configure their library search paths explicitly',
                      'licensing':'MIT llama.cpp build and original upstream notices only; proprietary firmware, drivers and AMD runtime binaries excluded',
                      'limitations':['Original development RUNPATHs may remain; matching target runtime and relocation need validation',
                                     'No installer, GPU probing, model weights or physical write authority']}
            add(archive,MANIFEST,(json.dumps(manifest,indent=2)+'\n').encode(),0o644)
        verify(candidate);os.link(candidate,output)
    return {'path':str(output),'sha256':hash_file(output),'bytes':output.stat().st_size,'status':'PASS',
            'scope':'CONTENT_VERIFIED_COMPILED_HIP_ARTIFACT_PACKAGE','hardware_execution':'NOT_RUN','production_qualified':False}


def main():
    p=argparse.ArgumentParser(description=__doc__);sub=p.add_subparsers(dest='action',required=True)
    a=sub.add_parser('package');a.add_argument('--source',required=True,type=Path);a.add_argument('--build',required=True,type=Path);a.add_argument('--output',required=True,type=Path)
    a=sub.add_parser('verify');a.add_argument('archive',type=Path);args=p.parse_args()
    try:
        result=verify(args.archive) if args.action=='verify' else package(args.source,args.build,args.output)
        print(json.dumps(result,indent=2))
    except (OSError,ValueError,LabError,tarfile.TarError) as error:p.exit(2,f'HIP artifact: {error}\n')


if __name__=='__main__':main()
