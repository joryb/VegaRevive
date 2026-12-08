"""Passive ELF dependency check of pinned community applications and runtimes.

Only system readelf/ld.so inspection runs. Never calls --version/help or executes
the application: these community revisions load GPU backends before parsing.
"""
import argparse
from collections import defaultdict
import filecmp
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import selectors
import shutil
import stat
import subprocess
import time
from .community import record,external,RESERVE,terminate_group
from .lab import LabError,hash_file
from .oci import safe_members,descriptor
from inference.hip_deployment import relocate_elf,loader_dependencies


def trusted_tool(path):
    resolved=Path(path).resolve(strict=True);metadata=resolved.stat()
    if not stat.S_ISREG(metadata.st_mode) or metadata.st_uid!=0 or metadata.st_mode&0o022:
        raise LabError('root-owned non-writable system inspection tool required')
    return resolved


def runtime_path(value):
    path=Path(value)
    if not isinstance(value,str) or not value or path.is_absolute() or '..' in path.parts or path.as_posix()!=value:
        raise LabError('canonical relative runtime manifest path required')
    return path


def run_tool(argv,*,env,timeout,cwd='/'):
    """Bound system-inspector output while reading, not after allocation."""
    child=subprocess.Popen(argv,env=env,cwd=cwd,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,start_new_session=True,bufsize=0)
    captured={child.stdout:bytearray(),child.stderr:bytearray()};started=time.monotonic();finished=False
    try:
        with selectors.DefaultSelector() as selector:
            for stream in captured:
                os.set_blocking(stream.fileno(),False);selector.register(stream,selectors.EVENT_READ)
            while selector.get_map():
                if time.monotonic()-started>timeout:raise subprocess.TimeoutExpired(argv,timeout)
                for key,_ in selector.select(.1):
                    block=os.read(key.fileobj.fileno(),64*1024)
                    if not block:selector.unregister(key.fileobj);continue
                    data=captured[key.fileobj]
                    if len(data)+len(block)>1024**2:raise LabError('system inspector output exceeded resource bound')
                    data.extend(block)
                if child.poll() is not None and not finished:
                    terminate_group(child);finished=True
        code=child.wait(timeout=max(.01,timeout-(time.monotonic()-started)))
        return subprocess.CompletedProcess(argv,code,captured[child.stdout].decode('utf-8','replace'),captured[child.stderr].decode('utf-8','replace'))
    finally:
        terminate_group(child)
        for stream in captured:stream.close()


def bind_sources(root,image,index):
    """Bind source ELF bytes to a locked OCI layer, without trusting JSON claims."""
    layer=descriptor(image['layers'][index]);blob=root.parent/'layer.tar.gz'
    if blob.is_symlink() or not blob.is_file() or blob.stat().st_size!=layer['size'] or 'sha256:'+hash_file(blob)!=layer['digest']:
        raise LabError('application source layer digest/size differs from immutable image lock')
    if not root.is_dir():raise LabError('application artifact directory required')
    sources={};total=0
    for source in sorted(root.iterdir()):
        if source.is_symlink() or not stat.S_ISREG(source.stat().st_mode):raise LabError('only regular application source files admitted')
        total+=source.stat().st_size
        if total>512*1024**2:raise LabError('bounded application subset required')
        with source.open('rb') as stream:magic=stream.read(4)
        if magic!=b'\x7fELF':continue
        sources[source.name]={'source_path':str(source),'bytes':source.stat().st_size,'sha256':hash_file(source)}
    found={}
    with safe_members(blob) as members:
        for archive,item in members:
            path=Path(item.name.removeprefix('./'))
            if not item.isfile() or path.parent.as_posix() not in ('usr/local/bin','usr/local/lib') or path.name not in sources:continue
            digest=sha256();actual=0;magic=b''
            with archive.extractfile(item) as stream:
                while block:=stream.read(1024**2):
                    if not actual:magic=block[:4]
                    actual+=len(block);digest.update(block)
            expected=sources[path.name]
            if actual!=item.size or actual!=expected['bytes'] or magic!=b'\x7fELF' or digest.hexdigest()!=expected['sha256']:
                raise LabError('application ELF differs from locked tar payload: '+path.name)
            if path.name in found:raise LabError('ambiguous application basename in source layer')
            found[path.name]={**expected,'source_member':item.name,'layer_index':index,'layer':layer,
                'layer_path':str(blob),'binding':'LOCKED_OCI_TAR_PAYLOAD_SHA256'}
    if set(found)!=set(sources):raise LabError('application ELF is absent from locked source layer')
    if 'sha256:'+hash_file(blob)!=layer['digest']:raise LabError('application layer changed during inspection')
    return found


def dynamic(path):
    result=run_tool([str(trusted_tool('/usr/bin/readelf')),'--dynamic','--wide',str(path)],timeout=20,
                          env={'PATH':'/usr/bin:/bin','LANG':'C'},cwd='/')
    if result.returncode or len(result.stdout)>1024**2:raise LabError('bounded ELF dynamic metadata required')
    needed=re.findall(r'\(NEEDED\).*?\[([^\]]+)\]',result.stdout)
    sonames=re.findall(r'\(SONAME\).*?\[([^\]]+)\]',result.stdout)
    if any(not re.fullmatch(r'[A-Za-z0-9_.+-]+',x) for x in (*needed,*sonames)) or len(sonames)>1:raise LabError('unsafe ELF dependency name')
    return needed,sonames[0] if sonames else None


def inspect(version,runtime,application,libraries,output):
    if version not in ('6.4.4','7.2.1'):raise LabError('pinned community version required')
    runtime=external(runtime);application=external(application);libraries=external(libraries);output=external(output)
    if any(':' in str(p) or '\n' in str(p) or '\r' in str(p) for p in (runtime,application,libraries,output)):
        raise LabError('private paths must not contain environment-list separators or newlines')
    receipt=runtime/'RUNTIME.json'
    fd=os.open(receipt,os.O_RDONLY|getattr(os,'O_NONBLOCK',0)|getattr(os,'O_NOFOLLOW',0))
    with os.fdopen(fd,'rb') as stream:
        if not stat.S_ISREG(os.fstat(stream.fileno()).st_mode):raise LabError('bounded regular runtime receipt required')
        raw=stream.read(16*1024**2+1)
    if len(raw)>16*1024**2:raise LabError('bounded runtime receipt required')
    manifest=json.loads(raw);base=record('rocm-'+version);image=record('llama-'+version)
    if manifest.get('status')!='PASS' or manifest.get('image')!=base['immutable_image'] or manifest.get('ordered_layers')!=base['layers'] or image['layers'][:len(base['layers'])]!=base['layers']:
        raise LabError('stage must pass and exact ROCm base layers must prefix the selected llama image')
    runtime_files={}
    for row in manifest['regular_files']:
        file=runtime/runtime_path(row['path'])
        if not file.resolve().is_relative_to(runtime) or file.is_symlink() or not file.is_file() or hash_file(file)!=row['sha256'] or file.resolve() in runtime_files:
            raise LabError('runtime content changed or duplicate manifest member')
        runtime_files[file.resolve()]=row['sha256']
    for row in manifest['links']:
        link=runtime/runtime_path(row['path']);target=runtime/runtime_path(row['target'])
        if not link.is_symlink() or target.resolve() not in runtime_files or link.resolve()!=target.resolve():raise LabError('runtime alias changed')
    # These two pinned image recipes publish applications in layer 9 and
    # libraries in layer 10. Never infer their identity from ARTIFACTS.json.
    bindings=defaultdict(list)
    for root,index in ((application,9),(libraries,10)):
        for name,row in bind_sources(root,image,index).items():bindings[name].append(row)
    for name,rows in bindings.items():
        first=rows[0]
        for row in rows[1:]:
            if (row['bytes'],row['sha256'])!=(first['bytes'],first['sha256']) or not filecmp.cmp(row['source_path'],first['source_path'],shallow=False):
                raise LabError('duplicate application artifact has differing original ELF bytes: '+name)
    total=sum(rows[0]['bytes'] for rows in bindings.values())
    if total>512*1024**2:raise LabError('bounded application subset required')
    if output.exists() or shutil.disk_usage(output.parent).free<total+RESERVE:raise LabError('new output plus disk reserve required')
    output.mkdir(mode=0o700);app=output/'application';app.mkdir(mode=0o700);copies=[];aliases=[]
    try:
        for name,rows in sorted(bindings.items()):
            source=Path(rows[0]['source_path']);target=app/name
            if shutil.disk_usage(output).free<rows[0]['bytes']+RESERVE:raise LabError('application copy reached disk reserve')
            shutil.copyfile(source,target);target.chmod(0o600)
            if hash_file(target)!=rows[0]['sha256']:raise LabError('application source changed during copy')
            changed=relocate_elf(target);needed,soname=dynamic(target)
            copies.append({'name':target.name,'source_path':str(source),'source_sha256':rows[0]['sha256'],
                'source_bindings':rows,'sha256':hash_file(target),'relocation':changed,'needed':needed,'soname':soname})
        for row in copies:
            soname=row['soname'];target=app/row['name']
            if not soname or soname==target.name:continue
            alias=app/soname
            if alias.exists() or alias.is_symlink():
                if not alias.resolve(strict=True).is_relative_to(app) or hash_file(alias)!=row['sha256'] or not filecmp.cmp(alias,target,shallow=False):
                    raise LabError('duplicate SONAME alias has differing ELF bytes')
                aliases.append({'soname':soname,'target':target.name,'binding':'EXISTING_IDENTICAL_ELF'})
            else:
                alias.symlink_to(target.name);aliases.append({'soname':soname,'target':target.name,'binding':'PRIVATE_RELATIVE_SYMLINK'})
        hip=app/'libggml-hip.so'
        needed,_=dynamic(hip)
        required={n for n in needed if n.startswith(('libhipblas.','librocblas.','libamdhip64.'))}
        if len(required)!=3:raise LabError('expected exact published HIP/BLAS needed edges')
        paths=sorted({str((runtime/r['path']).parent) for r in manifest['regular_files'] if '.so' in Path(r['path']).name})
        env={'PATH':'/usr/bin:/bin','LANG':'C','LD_LIBRARY_PATH':':'.join([str(app),*paths]),'HIP_VISIBLE_DEVICES':'','ROCR_VISIBLE_DEVICES':''}
        loader=trusted_tool('/lib64/ld-linux-x86-64.so.2');results=[]
        application_files={(app/r['name']).resolve():r['sha256'] for r in copies}
        for name in ('libggml-hip.so','llama-cli','llama-server','llama-bench'):
            command=[str(loader),'--list',str(app/name)]
            result=run_tool(command,env=env,cwd='/',timeout=30)
            (output/(name+'.loader.txt')).write_text(result.stdout+result.stderr)
            if result.returncode:raise LabError('passive loader dependency failure: '+name)
            rows=loader_dependencies(result.stdout,required=required if name=='libggml-hip.so' else {'libllama.so.0'})
            dependencies=[]
            for soname,path in rows:
                path=Path(path).resolve(strict=True)
                private=path.is_relative_to(runtime) or path.is_relative_to(app)
                if (soname.startswith(('libamd','libhsa','libhip','libroc','libLLVM','libMIOpen','librccl','libaqlprofile','libggml','libllama','libmtmd')) and not private) or (not private and not path.is_relative_to('/usr/lib')):
                    raise LabError('unadmitted runtime/host library resolution: '+soname)
                observed_digest=hash_file(path)
                expected_digest=runtime_files.get(path) if path.is_relative_to(runtime) else application_files.get(path) if path.is_relative_to(app) else None
                if private and expected_digest!=observed_digest:raise LabError('loader selected an unbound or changed private provider: '+soname)
                dependencies.append({'soname':soname,'path':str(path),'scope':'PRIVATE' if private else 'HOST_SYSTEM_ABI','sha256':observed_digest})
            results.append({'binary':name,'status':'PASS','command':command,'dependencies':dependencies})
        for rows in bindings.values():
            for row in rows:
                if hash_file(Path(row['source_path']))!=row['sha256']:raise LabError('original application source changed during inspection')
        report={'schema':1,'status':'PASS','scope':'PASSIVE_ELF_NEEDED_CLOSURE','version':version,
            'image':image['immutable_image'],'runtime_image':base['immutable_image'],'exact_base_layer_prefix_verified':True,
            'runtime_manifest_sha256':hash_file(receipt),'application_copies':copies,'soname_aliases':aliases,'loader_results':results,
            'application_layer_binding':'LOCKED_LAYER_9_AND_10_TAR_PAYLOAD_SHA256',
            'system_inspectors':{'readelf':'/usr/bin/readelf','loader':str(loader),'environment':'EXPLICIT_PRIVATE_LIBRARY_PATH_NO_INHERITED_LD_FLAGS'},
            'runtime_initialization':'NOT_RUN','application_execution':'NOT_RUN','gpu_execution':'NOT_RUN',
            'limitations':['ld.so --list maps needed libraries and checks versions; it does not establish full relocation, constructors, JIT or kernel dispatch.',
                'CLI/server/bench version/help are deliberately not invoked because backend loading precedes parsing.',
                'AMD libraries remain unchanged; only private copies of upstream llama search strings are shortened.',
                'System loader tracing parses/maps third-party ELF metadata; this is not a general malicious-ELF sandbox or proof about every IFUNC resolver.',
                'Runtime contents are checked against the retained staging manifest; that local receipt is not independent measurement authentication.']}
        (output/'PROBE.json').write_text(json.dumps(report,indent=2)+'\n');return report
    except BaseException as error:
        (output/'FAILED.json').write_text(json.dumps({'status':'FAIL','reason':str(error),'version':version,'gpu_execution':'NOT_RUN'})+'\n');raise


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('version');p.add_argument('--runtime',type=Path,required=True)
    p.add_argument('--application',type=Path,required=True);p.add_argument('--libraries',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args()
    try:print(json.dumps(inspect(a.version,a.runtime,a.application,a.libraries,a.output),indent=2))
    except (OSError,ValueError,KeyError,TypeError,LabError,subprocess.SubprocessError) as error:p.exit(2,f'Community ELF inspection: {error}\n')


if __name__=='__main__':main()
