"""Transactional, user-owned experimental environments; never installs host drivers."""
import argparse
from hashlib import file_digest
import json
import os
from pathlib import Path
import platform
import shutil
import signal
import subprocess
import sys
from time import monotonic
from uuid import uuid4

from control.sysfs import ControlError
from control.trial import lock, record
from validation.stock import document, private_directory
from . import bundle

ROOT = Path(__file__).resolve().parents[1]
RUNTIMES = ('cpu', 'vulkan', 'hip')
MARKER = 'VegaRevive isolated environments v1\n'


def host():
    try:
        fields=dict(line.split('=',1) for line in Path('/etc/os-release').read_text().splitlines() if '=' in line)
    except OSError: fields={}
    return {'system':platform.system(),'architecture':platform.machine(),
            'os_id':fields.get('ID','').strip('"'),'version':fields.get('VERSION_ID','').strip('"'),
            'kernel':platform.release()}


def digest(path):
    with path.open('rb') as handle:return file_digest(handle,'sha256').hexdigest()


def path_check(path):
    path=Path(path).absolute()
    if '..' in path.parts or path==ROOT or path.is_relative_to(ROOT) or path in ROOT.parents:
        raise ValueError('isolated environment root outside source and its parents required')
    if any(p.is_symlink() for p in (path,*path.parents)):
        raise ValueError('environment root must not traverse symbolic links')
    return path


def plan(runtime, root, *, archive=None, cache=None, experimental=False):
    if runtime not in RUNTIMES:raise ValueError('known runtime required')
    root=path_check(root);system=host();reasons=[]
    supported=system['system']=='Linux' and system['architecture']=='x86_64' and system['os_id']=='ubuntu' and system['version']=='24.04'
    if not supported:reasons.append('supported execution host is Ubuntu24.04 x86_64')
    if not experimental:reasons.append('no hardware-qualified production manifest; explicit experimental staging required')
    if runtime in ('vulkan','cpu') and archive is None:reasons.append('a verified developer-preview SDK archive is required; acquire/package separately')
    manifest=None
    if archive is not None:
        if Path(archive).is_symlink():raise ValueError('archive must not be a symlink')
        manifest=bundle.verify(archive)
        required={'bin/llama/llama-server','bin/llama/vr-vulkan-devices'} if runtime=='vulkan' else set()
        if not required.issubset(row['path'] for row in manifest['artifacts']):
            reasons.append('SDK lacks compiled Vulkan llama/device-discovery executables')
    if runtime=='hip' and archive is not None:raise ValueError('HIP staging uses the existing pinned HIP package laboratory, not an unrelated SDK payload')
    if runtime=='hip' and cache is None:reasons.append('explicit pinned package cache required for HIP staging')
    if root.exists():
        private_directory(root)
        if not (root/'.vegarevive-environments').is_file() or (root/'.vegarevive-environments').read_text()!=MARKER:
            reasons.append('existing directory is not a managed VegaRevive environment root')
    needed=(sum(r['bytes'] for r in manifest['artifacts']) if manifest else 0)+1024**3
    if runtime=='hip':
        spec=json.loads((ROOT/'rocm/noble-hip-lock.json').read_text())
        needed+=sum(row['installed_kib']*1024+row['bytes'] for row in spec['packages'].values())
    ancestor=root
    while not ancestor.exists():ancestor=ancestor.parent
    free=shutil.disk_usage(ancestor).free
    if free<needed:reasons.append('insufficient disk reserve for isolated staging')
    return {'schema':1,'status':'BLOCKED' if reasons else 'PLANNED','runtime':runtime,'root':str(root),
            'method':'pinned_hip_laboratory' if runtime=='hip' else 'verified_sdk_archive',
            'manifest_sha256':digest(archive) if archive else None,'experimental':experimental,
            'production_activation':'BLOCKED','host':system,'minimum_free_bytes':needed,'free_bytes':free,
            'reasons':reasons,'host_driver_changes':False,'model_downloads':False}


class Manager:
    def __init__(self, root, create=False):
        self.root=path_check(root)
        if not self.root.exists():
            if not create:raise ValueError('environment root not initialized')
            self.root.mkdir(mode=0o700,parents=False)
            (self.root/'.vegarevive-environments').write_text(MARKER)
            record(self.root,'state.json',{'schema':1,'active':{},'generations':{}})
        private_directory(self.root)
        marker=self.root/'.vegarevive-environments'
        if marker.is_symlink() or marker.read_text()!=MARKER:raise ValueError('unrecognized environment root')
        (self.root/'generations').mkdir(mode=0o700,exist_ok=True)
        private_directory(self.root/'generations')

    def read(self):
        value=document(self.root/'state.json')
        if not isinstance(value,dict) or value.get('schema')!=1 or not isinstance(value.get('active'),dict) or not isinstance(value.get('generations'),dict):
            raise ValueError('malformed installation journal')
        import re
        if len(value['generations'])>128:raise ValueError('installation journal exceeds generation limit')
        for key,row in value['generations'].items():
            if not isinstance(row,dict) or not re.fullmatch(r'(cpu|hip|vulkan)-[a-f0-9]{32}',key) or row.get('runtime') not in RUNTIMES or not key.startswith(row['runtime']+'-'):
                raise ValueError('invalid generation identity')
            if row.get('status') not in ('PENDING','FAILED','INTERRUPTED','STAGED_EXPERIMENTAL','UNINSTALLED','UNINSTALLED_WITH_PRESERVED_FILES'):
                raise ValueError('unknown generation state')
            if row.get('previous') is not None and (row['previous'] not in value['generations'] or value['generations'][row['previous']]['runtime']!=row['runtime'] or row['previous']==key):
                raise ValueError('invalid rollback generation')
            if 'worker_pid' in row and (type(row['worker_pid']) is not int or row['worker_pid']<1):raise ValueError('invalid worker identity')
            if row['status']=='STAGED_EXPERIMENTAL':
                if not isinstance(row.get('files'),dict) or not row['files']:raise ValueError('empty or invalid completed stage inventory')
                for name,entry in row['files'].items():
                    if not bundle.safe_name(name) or not isinstance(entry,dict):raise ValueError('invalid managed file record')
                    if entry.get('kind')=='file' and not re.fullmatch('[a-f0-9]{64}',str(entry.get('sha256'))):raise ValueError('invalid file digest')
                    if entry.get('kind') not in ('file','symlink'):raise ValueError('unknown payload file kind')
        for name,key in value['active'].items():
            if name not in RUNTIMES or key not in value['generations'] or value['generations'][key]['runtime']!=name or value['generations'][key]['status']!='STAGED_EXPERIMENTAL':
                raise ValueError('active generation is not a completed isolated stage')
        return value

    def save(self,state):record(self.root,'state.json',state)

    def payload(self,key):
        path=self.root/'generations'/key/'payload'
        if any(p.is_symlink() for p in (path,path.parent)):
            raise ValueError('generation paths may not be symlinks')
        return path

    def install(self,runtime,*,archive=None,cache=None,experimental=False,offline=False):
        proposal=plan(runtime,self.root,archive=archive,cache=cache,experimental=experimental)
        if proposal['status']!='PLANNED':raise ValueError('; '.join(proposal['reasons']))
        with lock(self.root/'transaction-lock'):
            state=self.read()
            if any(row['status']=='PENDING' for row in state['generations'].values()):
                raise ValueError('interrupted installation must be recovered first')
            key=runtime+'-'+uuid4().hex;directory=self.root/'generations'/key;directory.mkdir(mode=0o700)
            entry={'runtime':runtime,'status':'PENDING','previous':state['active'].get(runtime),'plan':proposal,'hardware_certification':'NOT_RUN'}
            state['generations'][key]=entry;self.save(state)
            try:
                if runtime=='hip':
                    command=[sys.executable,'-m','rocm.lab','stage',str(self.payload(key)),'--cache',str(Path(cache).resolve()),'--with-hipblas']
                    if offline:command.append('--offline')
                    with (directory/'install.log').open('xb') as log:
                        child=subprocess.Popen(command,stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
                        entry['worker_pid']=child.pid;self.save(state)
                        try:code=child.wait(timeout=1200)
                        except BaseException:
                            os.killpg(child.pid,signal.SIGTERM)
                            try:child.wait(timeout=5)
                            except subprocess.TimeoutExpired:os.killpg(child.pid,signal.SIGKILL);child.wait(timeout=5)
                            raise
                    if code:raise ValueError('HIP laboratory staging failed; inspect retained install.log')
                else:
                    # Reverify the supplied archive inside the existing staging engine.
                    if digest(archive)!=proposal['manifest_sha256']:raise ValueError('archive changed after planning')
                    bundle.stage(archive,self.payload(key))
                    if digest(archive)!=proposal['manifest_sha256']:raise ValueError('archive changed during staging')
                files={}
                for path in self.payload(key).rglob('*'):
                    name=path.relative_to(self.payload(key)).as_posix()
                    if path.is_symlink():
                        target=os.readlink(path)
                        if Path(target).is_absolute() or not path.resolve().is_relative_to(self.payload(key)):
                            raise ValueError('staged symbolic link must resolve to a file inside this payload')
                        files[name]={'kind':'symlink','target':target}
                    elif path.is_file():files[name]={'kind':'file','sha256':digest(path)}
                entry.update(status='STAGED_EXPERIMENTAL',files=files)
                state['active'][runtime]=key;self.save(state)
            except BaseException as exc:
                entry.update(status='FAILED',error=type(exc).__name__+': '+str(exc));self.save(state)
                raise
            return {'status':'STAGED_EXPERIMENTAL','runtime':runtime,'generation':key,'path':str(self.payload(key)),
                    'production_activation':'BLOCKED','hardware_certification':'NOT_RUN'}

    def verify(self,key):
        state=self.read();row=state['generations'][key];base=self.payload(key)
        if row['status']!='STAGED_EXPERIMENTAL':raise ValueError('completed generation required')
        actual={}
        for p in base.rglob('*'):
            name=p.relative_to(base).as_posix()
            if p.is_symlink():
                target=os.readlink(p)
                if Path(target).is_absolute() or not p.resolve().is_relative_to(base):
                    raise ValueError('invalid managed payload symlink')
                actual[name]={'kind':'symlink','target':target}
            elif p.is_file():actual[name]={'kind':'file','sha256':digest(p)}
        if any(actual.get(name)!=expected for name,expected in row['files'].items()):
            raise ValueError('installed managed payload changed or is incomplete')
        extra=sorted(set(actual)-set(row['files']))
        return {'status':'PASS','scope':'recorded managed-file content integrity only',
                'generation':key,'files':len(row['files']),'untracked_files':extra,
                'runtime_execution_integrity':'NOT_VERIFIED','hardware_certification':'NOT_RUN'}

    def rollback(self,runtime):
        with lock(self.root/'transaction-lock'):
            state=self.read();key=state['active'].get(runtime)
            if key is None:raise ValueError('no active generation')
            previous=state['generations'][key]['previous']
            if previous:
                self.verify(previous);state['active'][runtime]=previous
            else:state['active'].pop(runtime)
            self.save(state)
            return {'status':'ROLLED_BACK','active_generation':previous,'payloads_preserved':True}

    def recover(self):
        with lock(self.root/'transaction-lock'):
            state=self.read();recovered=[]
            for key,row in state['generations'].items():
                if row['status']=='PENDING':
                    pid=row.get('worker_pid')
                    if pid:
                        try:os.kill(pid,0)
                        except ProcessLookupError:pass
                        else:raise ValueError('recorded worker PID is still present; unattended recovery refused')
                    row.update(status='INTERRUPTED',recovery='partial payload retained; active environment not changed');recovered.append(key)
            self.save(state);return {'status':'RECOVERED','generations':recovered,'deleted_files':0}

    def uninstall(self,runtime):
        with lock(self.root/'transaction-lock'):
            state=self.read();removed=[];preserved=[]
            for key,row in state['generations'].items():
                if row['runtime']!=runtime or row['status']!='STAGED_EXPERIMENTAL':continue
                base=self.payload(key)
                for path in base.rglob('*'):
                    name=path.relative_to(base).as_posix()
                    if (path.is_file() or path.is_symlink()) and name not in row['files']:
                        preserved.append(key+'/'+name)
                for name,expected in row['files'].items():
                    path=base/name
                    # Derive deletion authority from safe relative paths and actual digests.
                    if not bundle.safe_name(name) or any(parent.is_symlink() for parent in path.parents if parent.is_relative_to(base)):
                        preserved.append(key+'/'+name);continue
                    if expected.get('kind')=='symlink':
                        if path.is_symlink() and os.readlink(path)==expected['target']:
                            path.unlink();removed.append(key+'/'+name)
                        else:preserved.append(key+'/'+name)
                        continue
                    if path.resolve()!=path or not path.is_file() or path.is_symlink():
                        preserved.append(key+'/'+name);continue
                    if digest(path)!=expected.get('sha256'):preserved.append(key+'/'+name);continue
                    path.unlink();removed.append(key+'/'+name)
                row['status']='UNINSTALLED_WITH_PRESERVED_FILES' if any(p.startswith(key+'/') for p in preserved) else 'UNINSTALLED'
            state['active'].pop(runtime,None);self.save(state)
            return {'status':'UNINSTALLED_MANAGED_FILES','removed_files':len(removed),'preserved_files':preserved,
                    'logs_and_partial_generations_preserved':True}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    actions=parser.add_mutually_exclusive_group()
    for action in ('plan','check','dry-run','rollback','uninstall','recover','verify'):
        actions.add_argument('--'+action,action='store_true')
    parser.add_argument('--runtime',choices=RUNTIMES,default='vulkan')
    parser.add_argument('--root',type=Path,default=Path.home()/'.local/share/vegarevive/environments')
    parser.add_argument('--output',type=Path)
    parser.add_argument('--bundle',type=Path);parser.add_argument('--cache',type=Path)
    parser.add_argument('--experimental',action='store_true');parser.add_argument('--offline',action='store_true')
    parser.add_argument('--yes',action='store_true');args=parser.parse_args()
    try:
        if args.plan or args.check or args.dry_run:
            result=plan(args.runtime,args.root,archive=args.bundle,cache=args.cache,experimental=args.experimental)
            result['mutation_performed']=False
        else:
            if not args.yes:
                if not sys.stdin.isatty():raise ValueError('--yes is required for unattended environment changes')
                if input('Proceed with isolated VegaRevive environment change? [y/N] ').lower()!='y':raise ValueError('operator declined')
            if args.rollback or args.uninstall or args.recover or args.verify:
                manager=Manager(args.root)
                if args.rollback:result=manager.rollback(args.runtime)
                elif args.uninstall:result=manager.uninstall(args.runtime)
                elif args.recover:result=manager.recover()
                else:result=manager.verify(manager.read()['active'][args.runtime])
            else:
                proposal=plan(args.runtime,args.root,archive=args.bundle,cache=args.cache,experimental=args.experimental)
                if proposal['status']!='PLANNED':raise ValueError('; '.join(proposal['reasons']))
                args.root.parent.mkdir(parents=True,exist_ok=True)
                result=Manager(args.root,create=True).install(args.runtime,archive=args.bundle,cache=args.cache,experimental=args.experimental,offline=args.offline)
        text=json.dumps(result,indent=2)+'\n'
        if args.output:
            if args.output.is_symlink():raise ValueError('output must not be a symlink')
            with args.output.open('x') as handle:handle.write(text)
        print(text,end='')
    except (ValueError,KeyError,OSError,ControlError,RuntimeError,subprocess.SubprocessError) as exc:
        parser.exit(2,f'Environment manager: {exc}\n')

if __name__=='__main__':main()
