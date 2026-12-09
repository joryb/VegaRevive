"""Pinned community runtime acquisition in a private rootless Podman store.

Does not install a host driver, run a third-party entrypoint, expose home/network
or execute GPU workloads. Existing Stock admission remains required for compute.
"""
import argparse
from hashlib import sha256
import json
import os
import selectors
from pathlib import Path
import shutil
import signal
import subprocess
import time
from .lab import LabError,ensure_outside_repo,hash_file
from .oci import DIGEST,descriptor

ROOT=Path(__file__).resolve().parents[1]
LOCK=ROOT/'rocm/community-images.json'
GIB=1024**3
RESERVE=2*GIB


def load():
    document=json.loads(LOCK.read_text())
    if document.get('schema')!=1 or not isinstance(document.get('images'),dict):raise LabError('community image lock required')
    return document


def record(profile):
    images=load()['images']
    if profile not in images:raise LabError('unknown explicitly supported research profile')
    row=images[profile]
    if (row.get('repository') not in ('docker.io/kyuz0/llamacpp-toolbox-gfx900','docker.io/kyuz0/rocm-toolbox-gfx900',
            'docker.io/kyuz0/pytorch-toolbox-gfx900','docker.io/kyuz0/vllm-toolbox-gfx900','docker.io/kyuz0/comfy-toolbox-gfx900')
            or not DIGEST.fullmatch(row.get('manifest_digest','')) or row.get('immutable_image')!=row['repository']+'@'+row['manifest_digest']):
        raise LabError('unsupported image identity')
    layers=row.get('layers')
    if not isinstance(layers,list) or not layers or len(layers)>1024:raise LabError('bounded layers required')
    if sum(descriptor(x)['size'] for x in layers)!=row.get('compressed_layer_bytes'):raise LabError('layer sizes differ from lock')
    return row


def external(path):
    path=Path(path).absolute()
    if any(p.is_symlink() for p in (path,*path.parents)):raise LabError('private storage cannot traverse symlinks')
    return ensure_outside_repo(path)


def plan(profile,storage,engine="podman"):
    if engine not in ('podman','docker'):raise LabError('explicit Podman or Docker engine required')
    storage=external(storage);image=record(profile)
    parent=storage
    while not parent.exists():parent=parent.parent
    free=shutil.disk_usage(parent).free
    # Resource estimate, not an assertion about all layer expansion ratios.
    estimate=4*image['compressed_layer_bytes']+RESERVE
    reasons=[]
    if os.name!='posix' or not Path('/proc').is_dir():reasons.append('rootless deployment requires Linux')
    if hasattr(os,'geteuid') and os.geteuid()==0:reasons.append('run as an unprivileged operator')
    if not shutil.which(engine):reasons.append(engine+' unavailable; no host installation attempted')
    docker_store=None
    if engine=='docker' and shutil.which('docker'):
        try:
            observed=subprocess.run([shutil.which('docker'),'info','--format','{{.DockerRootDir}}'],capture_output=True,text=True,timeout=5,check=True)
            docker_store=observed.stdout.strip()
            # Docker stores layers on its daemon filesystem, not --storage.
            # Never assume an output directory moves the daemon's image store.
            probe=Path(docker_store)
            while not probe.exists() and probe.parent!=probe:probe=probe.parent
            free=min(free,shutil.disk_usage(probe).free)
        except (OSError,subprocess.SubprocessError,ValueError) as exc:reasons.append('Docker daemon/storage inspection failed: '+str(exc))
    if free<estimate:reasons.append('insufficient storage for conservative image expansion estimate and reserve')
    return {'schema':1,'profile':profile,'status':'BLOCKED' if reasons else 'PASS','scope':'ROOTLESS_ACQUISITION_PLAN' if engine=='podman' else 'DOCKER_ACQUISITION_PLAN',
        'engine':engine,'docker_store':docker_store,'image':image['immutable_image'],'source_commit':load()['source_commit'],'storage':str(storage),
        'compressed_bytes':image['compressed_layer_bytes'],'estimated_required_bytes':estimate,'available_bytes':free,
        'reserve_bytes':RESERVE,'reasons':reasons,'host_driver_changes':False,'host_security_changes':False,
        'hardware_execution':'NOT_RUN','production_qualified':False,
        'limitations':['Estimate is conservative planning only; live pull monitors enforce reserve/time/log limits.',
            'Image identity does not establish source reproducibility, license clearance or native kernel correctness.',
            'The image is Ubuntu-based; a Fedora43 reference host is not a container kernel. Host AMDGPU/KFD remain host responsibilities.']}


def podman_prefix(storage):
    binary=shutil.which('podman')
    if not binary:raise LabError('rootless Podman required; no global installation performed')
    return [binary,'--remote=false','--root',str(storage/'store'),'--runroot',str(storage/'run'),
            '--storage-driver','vfs','--events-backend','file']


def private_environment(storage,*,create=False):
    """Preserve HOME; explicitly isolate Podman configuration/auth locations."""
    storage=Path(storage)
    paths={'PATH':'/usr/bin:/bin','LANG':'C.UTF-8',
        'CONTAINERS_CONF':str(storage/'config/containers.conf'),
        'CONTAINERS_REGISTRIES_CONF':str(storage/'config/registries.conf'),
        'CONTAINERS_STORAGE_CONF':str(storage/'config/storage.conf'),
        'XDG_CONFIG_HOME':str(storage/'config'),'XDG_DATA_HOME':str(storage/'data'),
        'XDG_RUNTIME_DIR':str(storage/'run'),'DOCKER_CONFIG':str(storage/'docker-config'),
        'REGISTRY_AUTH_FILE':str(storage/'auth.json'),'TMPDIR':str(storage/'tmp')}
    for key in ('HOME','USER','LOGNAME'):
        if key in os.environ:paths[key]=os.environ[key]
    if create:
        for name in ('config','data','run','docker-config','tmp'):(storage/name).mkdir(mode=0o700)
        files={storage/'config/containers.conf':'[containers]\nvolumes = []\n[engine]\nremote = false\n',
            storage/'config/registries.conf':'unqualified-search-registries = []\n',
            storage/'config/storage.conf':'[storage]\ndriver = "vfs"\ngraphroot = '+json.dumps(str(storage/'store'),ensure_ascii=False)+'\nrunroot = '+json.dumps(str(storage/'run'),ensure_ascii=False)+'\n'}
        for path,body in files.items():
            with path.open('x') as output:output.write(body)
            path.chmod(0o600)
    return paths


def terminate_group(child):
    try:os.killpg(child.pid,signal.SIGTERM)
    except ProcessLookupError:pass
    try:child.wait(timeout=2)
    except subprocess.TimeoutExpired:pass
    # The Podman parent can exit before a descendant. Finish its owned group.
    try:os.killpg(child.pid,signal.SIGKILL)
    except ProcessLookupError:pass
    child.wait()


def acquire(profile,storage,engine='podman'):
    preview=plan(profile,storage,engine)
    if preview['status']!='PASS':raise LabError('; '.join(preview['reasons']))
    storage=external(storage)
    if storage.exists():raise LabError('new private image workspace required; preserve previous attempts')
    storage.mkdir(mode=0o700)
    status='FAIL';reason=None;exit_code=None;child=None;argv=[];start=time.monotonic()
    log_path=storage/'pull.log';log_path.touch(mode=0o600,exist_ok=False)
    try:
        env=private_environment(storage,create=True)
        auth=storage/'auth.json';auth.write_text('{"auths":{}}\n');auth.chmod(0o600)
        argv=(podman_prefix(storage)+['pull','--authfile',str(auth),'--platform','linux/amd64',preview['image']] if engine=='podman' else
              [shutil.which('docker'),'--config',str(storage/'docker-config'),'pull','--platform','linux/amd64',preview['image']])
        # A pipe bounds parent log writes without RLIMIT_FSIZE, which would also
        # truncate every image/storage file created by Podman and its helpers.
        with log_path.open('ab',buffering=0) as log,selectors.DefaultSelector() as selector:
            child=subprocess.Popen(argv,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,
                env=env,start_new_session=True,bufsize=0)
            os.set_blocking(child.stdout.fileno(),False)
            selector.register(child.stdout,selectors.EVENT_READ)
            written=0;group_finished=False
            while True:
                if time.monotonic()-start>900:raise LabError('rootless pull exceeded 15 minute limit')
                if min(shutil.disk_usage(storage).free,shutil.disk_usage('/').free if engine=='docker' else shutil.disk_usage(storage).free)<RESERVE:raise LabError('rootless pull reached required free-space reserve')
                events=selector.select(.25)
                for key,_ in events:
                    block=os.read(key.fileobj.fileno(),64*1024)
                    if not block:
                        selector.unregister(key.fileobj)
                        continue
                    remaining=4*1024**2-written
                    if block:
                        log.write(block[:remaining]);written+=min(len(block),remaining)
                    if len(block)>remaining:raise LabError('pull log exceeded resource bound')
                if child.poll() is not None and not group_finished:
                    terminate_group(child);group_finished=True
                if child.poll() is not None and not selector.get_map():break
            exit_code=child.returncode
            if exit_code:raise LabError('rootless image pull failed; inspect preserved private log')
            status='PASS'
    except (OSError,LabError,KeyboardInterrupt) as error:
        reason=str(error) or type(error).__name__
    finally:
        if child is not None:
            terminate_group(child)
            exit_code=child.returncode
            child.stdout.close()
        result={**preview,'status':status,'scope':'ROOTLESS_IMAGE_ACQUISITION' if engine=='podman' else 'DOCKER_IMAGE_ACQUISITION','argv':argv,'exit_code':exit_code,
            'reason':reason,'log_sha256':hash_file(log_path),'image_code_executed':False,
            'hardware_execution':'NOT_RUN','elapsed_s':time.monotonic()-start,
            'private_configuration':True,'log_limit_bytes':4*1024**2,'reserve_monitor_interval_s':.25}
        (storage/'ACQUISITION.json').write_text(json.dumps(result,indent=2)+'\n')
    if status!='PASS':raise LabError(reason or 'acquisition failed')
    return result


def sandbox(profile,storage,output):
    """Fixed no-GPU version command for a future admitted rootless host."""
    storage=external(storage);output=external(output);image=record(profile)
    if not profile.startswith('llama-'):raise LabError('version sandbox implemented for llama profiles only')
    if not output.is_dir() or output.stat().st_mode&0o077:raise LabError('caller-owned private output directory required')
    # This preview is not an executor and does not confer physical admission.
    argv=podman_prefix(storage)+['run','--rm','--pull=never','--network=none','--read-only','--cap-drop=ALL',
        '--security-opt=no-new-privileges','--userns=keep-id','--pids-limit=128','--memory=2g','--cpus=2',
        '--env=HIP_VISIBLE_DEVICES=','--env=ROCR_VISIBLE_DEVICES=','--entrypoint=/usr/local/bin/llama-cli',
        '--tmpfs=/tmp:rw,nosuid,nodev,size=128m',image['immutable_image'],'--version']
    return {'status':'PASS','scope':'NO_GPU_VERSION_SANDBOX_PREVIEW','argv':argv,'environment':private_environment(storage),'execution':'NOT_RUN',
            'no_home_or_credentials_mounted':True,'hardware_admission':'NOT_GRANTED','production_qualified':False}


def main():
    p=argparse.ArgumentParser(description=__doc__);s=p.add_subparsers(dest='action',required=True)
    s.add_parser('list')
    for name in ('plan','acquire','version-plan'):
        a=s.add_parser(name);a.add_argument('profile');a.add_argument('--storage',required=True,type=Path);a.add_argument('--engine',choices=('podman','docker'),default='podman')
        if name=='version-plan':a.add_argument('--output',required=True,type=Path)
    a=p.parse_args()
    try:
        if a.action=='list':result={'profiles':sorted(load()['images']),'existing_native_hip':'python3 -m inference.hip_deployment --help',
            'existing_vulkan':'python3 -m inference.llama_lab --help','hardware_execution':'NOT_RUN'}
        elif a.action=='plan':result=plan(a.profile,a.storage,a.engine)
        elif a.action=='acquire':result=acquire(a.profile,a.storage,a.engine)
        else:
            if a.engine!='podman':raise LabError('version-plan is rootless Podman only; Docker acquisition is available independently')
            result=sandbox(a.profile,a.storage,a.output)
        print(json.dumps(result,indent=2))
    except (OSError,ValueError,KeyError,TypeError,LabError) as error:p.exit(2,f'Community runtime: {error}\n')


if __name__=='__main__':main()
