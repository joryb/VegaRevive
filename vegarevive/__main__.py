"""Install an isolated llama runtime, diagnose devices, benchmark and serve locally."""
import argparse
from contextlib import contextmanager, ExitStack
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import secrets
import shutil
import signal
import socket
import subprocess
import sys
import time

from control.sysfs import ControlError
from rocm.lab import LabError

_OWNED_WORKERS={}


def digest(path):
    h=sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda:stream.read(1024*1024),b''):h.update(block)
    return h.hexdigest()


def private(path):
    path=Path(path).absolute()
    if any(p.is_symlink() for p in (path,*path.parents)):raise ValueError('private state must not traverse symlinks')
    path.mkdir(parents=True,mode=0o700,exist_ok=True)
    if path.stat().st_uid!=os.geteuid() or path.stat().st_mode&0o077:raise ValueError('state directory must be owned by you with mode 0700')
    return path


def save(path,value):
    import tempfile
    with tempfile.NamedTemporaryFile(mode='w',dir=path.parent,prefix=path.name+'.',delete=False) as stream:
        pending=Path(stream.name)
        json.dump(value,stream,indent=2,allow_nan=False);stream.write('\n');stream.flush();os.fsync(stream.fileno())
    os.replace(pending,path)


def read(path):
    if path.is_symlink() or not path.is_file() or path.stat().st_uid!=os.geteuid() or path.stat().st_size>4*1024**2:
        raise ValueError('owned regular bounded state file required')
    return json.loads(path.read_text())


@contextmanager
def lock(root):
    import fcntl
    with (root/'operator.lock').open('a') as stream:
        fcntl.flock(stream,fcntl.LOCK_EX)
        yield


@contextmanager
def runtime_use(root, backend, *, removing=False):
    import fcntl
    with (root / ('runtime-' + backend + '.lock')).open('a') as stream:
        try:
            mode = fcntl.LOCK_EX | fcntl.LOCK_NB if removing else fcntl.LOCK_SH
            fcntl.flock(stream, mode)
        except BlockingIOError as error:
            raise ValueError('runtime is in use; stop its workloads before uninstalling') from error
        yield


@contextmanager
def gpu_workload(root, cards):
    from control.sysfs import BDF
    from control.trial import lock as device_lock

    with ExitStack() as locks:
        for bdf in sorted({card['identity']['bdf'] for card in cards}):
            if not BDF.fullmatch(bdf):
                raise ValueError('canonical PCI device address required')
            try:
                locks.enter_context(device_lock(private(root / 'device-locks') / bdf))
            except ControlError as error:
                raise ControlError(f'GPU {bdf} is reserved by another VegaRevive workload') from error
        yield


def environment(runtime,backend):
    if any(k.startswith('HSA_OVERRIDE_GFX_VERSION') for k in os.environ):raise ValueError('architecture spoofing is prohibited')
    env={'PATH':'/usr/bin:/bin','LANG':'C.UTF-8','HOME':str(Path.home()),'OMP_NUM_THREADS':'2',
         'LD_LIBRARY_PATH':':'.join([runtime['bin'],*runtime['libraries']])}
    if backend=='cpu':env.update(MALLOC_ARENA_MAX='2',HIP_VISIBLE_DEVICES='',ROCR_VISIBLE_DEVICES='',GGML_VK_VISIBLE_DEVICES='')
    return env


def acquire_hip(root,args):
    """Wire the existing digest-bound acquisition/stager/loader into one install."""
    from rocm.community import RESERVE, record
    from rocm.community_runtime import cache_layer,stage
    from rocm.oci import extract_artifacts
    from rocm.community_loader import inspect
    cache=private(args.cache if args.cache else root/'cache')
    image=record('rocm-7.2.1');application=record('llama-7.2.1')
    layers={r['digest']:r for r in image['layers']+application['layers'][9:11]}
    cache_bytes=sum(r['size'] for r in layers.values() if not (cache/(r['digest'][7:]+'.tar.gz')).exists())
    # The pinned compute subset stages about 1.2 GiB. Budget separately for
    # the application layers, their private copies and the pinned headers.
    runtime_budget = 1280 * 1024**2
    application_budget = 512 * 1024**2
    extraction_bytes = runtime_budget + application_budget
    if root.stat().st_dev==cache.stat().st_dev:
        required=cache_bytes+extraction_bytes+RESERVE
        admitted=shutil.disk_usage(root).free>=required
    else:
        required=extraction_bytes+RESERVE
        admitted=(shutil.disk_usage(root).free>=required and shutil.disk_usage(cache).free>=cache_bytes+RESERVE)
    if not admitted:
        raise ValueError('HIP acquisition needs '+str((required+1024**3-1)//1024**3)+
                         'GiB free on the installation filesystem, and missing locked layers plus 2GiB reserve on --cache. No downloads started.')
    work=private(private(root/'builds')/('hip721-'+secrets.token_hex(6)))
    # stage() hashes every cached base layer before extraction. Avoid an
    # additional read of the multi-gigabyte base layer on every cache hit.
    for index, layer in enumerate(image['layers']):
        if not (cache / (layer['digest'][7:] + '.tar.gz')).exists():
            cache_layer('rocm-7.2.1', index, cache)
    stage('rocm-7.2.1',cache,work/'runtime',runtime_budget,selection='compute')
    sources=[]
    for i in (9,10):
        layer=cache_layer('llama-7.2.1',i,cache)
        folder=private(work/('application-layer-'+str(i)))
        # Bind_sources expects an original, hash-checked layer next to artifacts.
        try:os.link(layer['path'],folder/'layer.tar.gz')
        except OSError:shutil.copyfile(layer['path'],folder/'layer.tar.gz')
        extract_artifacts(folder/'layer.tar.gz',folder/'artifacts');sources.append(folder/'artifacts')
    inspect('7.2.1',work/'runtime',sources[0],sources[1],work/'loader')
    source = args.ggml_source
    if source is None:
        source = work / 'llama-source'
        subprocess.run(['git','init','-q',str(source)],check=True)
        subprocess.run(['git','-C',str(source),'sparse-checkout','set','--no-cone','/ggml/include/'],check=True)
        subprocess.run(['git','-C',str(source),'fetch','--depth','1','https://github.com/ggml-org/llama.cpp','c08d28d08871715fd68accffaeeb76ddcaede658'],check=True,timeout=120)
        subprocess.run(['git','-C',str(source),'checkout','-q','--detach','FETCH_HEAD'],check=True)
    args.bin_dir=work/'loader/application';args.ggml_source=source
    args.library_dir=sorted({p.parent for p in (work/'runtime').rglob('*.so*') if p.is_file()})
    return args


def install(root,args):
    override = getattr(args, 'hip_backend', None)
    override_hash = None
    if override is not None:
        from inference.hip_deployment import elf_search_strings
        from rocm.inventory import linked_library
        if args.backend != 'hip' or override.is_symlink():
            raise ValueError('--hip-backend requires the original regular file and --backend hip')
        override = override.resolve(strict=True)
        if set(linked_library(override)['architectures']) not in ({'gfx900'}, {'gfx902'}):
            raise ValueError('experimental HIP module must contain one native Vega target')
        if any(part != '$ORIGIN' and not (part.startswith('$ORIGIN/') and '..' not in part.split('/'))
               for row in elf_search_strings(override) for part in row['value'].split(':')):
            raise ValueError('experimental HIP module has an absolute or empty ELF library path; relocate it before registration')
        override_hash = digest(override)
    if args.bin_dir is None:
        if (root / ('runtime-' + args.backend + '.json')).exists():
            installed = runtime_for(root, args.backend)
            if override is None or override_hash == installed.get('hip_backend_override_sha256'):
                return {'status': 'ALREADY_INSTALLED', 'backend': args.backend, 'bin': installed['bin'], 'gpu_execution': 'NOT_RUN'}
            args.bin_dir = Path(installed['bin'])
            args.library_dir = list(map(Path, installed['libraries']))
        elif args.backend=='hip':
            missing = [tool for tool in ('git', 'c++') if not shutil.which(tool)]
            if missing:
                raise ValueError('install Ubuntu build dependencies before staging HIP: ' + ', '.join(missing))
            return install(root,acquire_hip(root,args))
        else:
            if args.backend!='vulkan':raise ValueError('CPU backend requires --bin-dir from an existing llama build')
            build=private(root/'builds')/('vulkan-'+secrets.token_hex(6))
            if shutil.disk_usage(root).free<2*1024**3:raise ValueError('Vulkan build requires at least 2GiB free persistent space')
            env={**os.environ,'VEGAREVIVE_LLAMA_COMMIT':'c08d28d08871715fd68accffaeeb76ddcaede658','VEGAREVIVE_BUILD_JOBS':'1'}
            subprocess.run([str(Path(__file__).resolve().parents[1]/'inference/build-llama-vulkan.sh'),str(build)],env=env,check=True)
            args.bin_dir=build/'build/bin'
    binary=args.bin_dir.resolve(strict=True)
    libraries=[str(p.resolve(strict=True)) for p in args.library_dir]
    if any(':' in p or '\n' in p for p in [str(binary),*libraries]):raise ValueError('library paths cannot contain list separators')
    files={}
    for name in ('llama-server','llama-bench'):
        p=binary/name
        if not p.is_file():raise ValueError('missing executable '+str(p))
        files[str(p)]=digest(p)
    for helper in ('vr-compute-devices','vr-vulkan-devices'):
        if (binary/helper).is_file():files[str(binary/helper)]=digest(binary/helper)
    for base in [binary,*map(Path,libraries)]:
        if not base.is_dir():raise ValueError('library directory required')
        candidates=list(base.glob('*.so*'))
        if (base/'rocblas/library').is_dir():candidates+=list((base/'rocblas/library').rglob('*'))
        for p in sorted(candidates):
            if p.is_file():files[str(p)]=digest(p)
    if args.backend=='hip' and not (binary/'libggml-hip.so').is_file():raise ValueError('native HIP backend library missing')
    if args.backend=='vulkan' and not list(binary.glob('libggml-vulkan.so*')):raise ValueError('Vulkan backend library missing')
    source_hashes={str(p):h for p,h in files.items()}
    current=root/('runtime-'+args.backend+'.json')
    if current.exists():
        installed=read(current)
        if (installed.get('source_files')==source_hashes and installed.get('libraries')==libraries
                and installed.get('hip_backend_override_sha256')==override_hash):
            runtime_for(root,args.backend)
            return {'status':'ALREADY_INSTALLED','backend':args.backend,'bin':installed['bin'],'gpu_execution':'NOT_RUN'}
    # Never chmod or mutate retained research inputs. Promote an owned copy.
    target=private(root/'runtimes')/(args.backend+'-'+secrets.token_hex(6))
    if shutil.disk_usage(root).free<sum(p.stat().st_size for p in binary.iterdir() if p.is_file())+512*1024**2:
        raise ValueError('insufficient persistent space for application copy plus 512MiB reserve')
    shutil.copytree(binary,target,symlinks=True)
    for name in ('llama-server','llama-bench','vr-compute-devices','vr-vulkan-devices'):
        if (target/name).is_file():(target/name).chmod(0o700)
    files={str(target/Path(p).name) if Path(p).parent==binary else p:h for p,h in files.items()}
    if override is not None:
        module = target / 'libggml-hip.so'
        module.unlink()  # Drop the copied entry before replacing it, including if it was a symlink.
        shutil.copyfile(override, module)
        files[str(module)] = override_hash
    if getattr(args,'ggml_source',None) is not None:
        source=args.ggml_source.resolve(strict=True)
        commit=subprocess.check_output(['git','-C',str(source),'rev-parse','HEAD'],text=True).strip()
        if commit!='c08d28d08871715fd68accffaeeb76ddcaede658':raise ValueError('PCI helper source must match pinned community c08d28d build')
        changes = subprocess.check_output(
            ['git', '-C', str(source), 'status', '--porcelain', '--untracked-files=all',
             '--ignored=matching', '--', 'ggml/include'], text=True,
        )
        if changes:
            raise ValueError('PCI helper requires an unmodified pinned ggml include directory')
        subprocess.run(['c++','-O2','-I'+str(source/'ggml/include'),str(Path(__file__).resolve().parents[1]/'inference/vulkan_devices.cpp'),
                        '-L'+str(target),'-Wl,-rpath,$ORIGIN','-l:libggml.so.0','-l:libggml-base.so.0','-o',str(target/'vr-compute-devices')],check=True,timeout=60)
        files[str(target/'vr-compute-devices')]=digest(target/'vr-compute-devices')
    binary=target
    runtime={'schema':1,'backend':args.backend,'bin':str(binary),'libraries':libraries,'files':files,'source_files':source_hashes,
             'installation':'local user runtime registration; source artifacts retained','hardware_execution':'NOT_RUN'}
    if override is not None:
        runtime['hip_backend_override_sha256'] = override_hash
    for name,expected in files.items():
        if digest(name)!=expected:raise ValueError('runtime changed during installation: '+name)
    # An explicitly CPU-selected version check cannot admit hardware execution.
    result=subprocess.run([str(binary/'llama-server'),'--version'],env=environment(runtime,'cpu'),cwd='/',capture_output=True,text=True,timeout=20)
    if result.returncode:raise ValueError('runtime loader/startup failed: '+result.stderr[-2000:])
    if override is not None:
        result = subprocess.run([sys.executable, '-c', 'import ctypes, sys; ctypes.CDLL(sys.argv[1])',
                                 str(binary / 'libggml-hip.so')],
                                env={**environment(runtime, 'cpu'), 'LD_BIND_NOW': '1'}, cwd='/',
                                capture_output=True, text=True, timeout=20)
        if result.returncode:
            raise ValueError('experimental HIP module failed immediate dependency resolution: ' + result.stderr[-2000:])
        runtime['experimental_backend_loader'] = 'PASS'
    runtime['version']=(result.stdout+result.stderr)[-2000:]
    with lock(root):
        if any(job['backend'] == args.backend for job in running_jobs(root)):
            raise ValueError('stop servers using this backend before replacing its registered runtime')
        save(root/('runtime-'+args.backend+'.json'),runtime)
    return {'status':'INSTALLED','backend':args.backend,'bin':str(binary),'version':runtime['version'],'gpu_execution':'NOT_RUN'}


def runtime_for(root,backend):
    path=root/('runtime-'+backend+'.json')
    if not path.exists():raise ValueError('backend not installed; run vegarevive install --backend '+backend+' --bin-dir /path/to/bin')
    runtime=read(path)
    if runtime.get('backend')!=backend:raise ValueError('runtime backend mismatch')
    for name,expected in runtime['files'].items():
        if digest(name)!=expected:raise ValueError('runtime file changed; inspect/reinstall: '+name)
    return runtime


def uninstall(root, backend):
    with lock(root), runtime_use(root, backend, removing=True):
        if any(job['backend'] == backend for job in running_jobs(root)):
            raise ValueError('runtime is in use; stop its servers before uninstalling')
        return remove_registered_runtime(root, backend)


def remove_registered_runtime(root, backend):
    """Remove the owned executable copy with the operator and runtime locks held."""
    registration = root / ('runtime-' + backend + '.json')
    if not registration.exists():
        return {'status': 'NOT_INSTALLED', 'backend': backend}
    runtime = read(registration)
    binary = Path(runtime['bin'])
    owned = root / 'runtimes'
    if (runtime.get('backend') != backend or binary.parent != owned or owned.is_symlink()
            or binary.is_symlink() or not re.fullmatch(backend + r'-[0-9a-f]{12}', binary.name)):
        raise ValueError('runtime is outside the managed installation directory')
    if binary.exists():
        private(owned)
        if not binary.is_dir() or binary.stat().st_uid != os.geteuid():
            raise ValueError('expected an owned runtime directory')
        shutil.rmtree(binary)
    registration.unlink()
    return {'status': 'UNINSTALLED', 'backend': backend}


def devices():
    from control.sysfs import inventory
    result=inventory()
    for index,d in enumerate(result['devices']):
        d['operator_index']=index
    result['gpu_execution']='NOT_RUN'
    return result


def selected_devices(selection,backend):
    from control.access import accessible
    fleet=devices()['devices'];selected=[]
    for token in selection.split(','):
        matches=[d for d in fleet if d['identity']['bdf']==token] if ':' in token else ([fleet[int(token)]] if token.isdecimal() and int(token)<len(fleet) else [])
        if len(matches)!=1:raise ValueError('device absent or ambiguous: '+token+'; run vegarevive devices')
        d=matches[0]
        if d['identity']['bdf'] in [x['identity']['bdf'] for x in selected]:raise ValueError('duplicate device selection')
        if not accessible(d,hip=backend=='hip'):raise ValueError('device '+d['identity']['bdf']+' render/KFD access denied or mismatched; run vegarevive doctor')
        selected.append(d)
    if not selected:raise ValueError('explicit device selection required')
    return selected


def runtime_names(runtime,backend,cards):
    if backend=='cpu':return []
    if backend == 'hip':
        from control.access import kfd_architecture
        from rocm.inventory import linked_library
        carrier = (Path(runtime['bin']) / 'libggml-hip.so').resolve(strict=True)
        coverage = linked_library(carrier)['architectures']
        for card in cards:
            architecture = kfd_architecture(card)
            if architecture not in coverage:
                device = card['identity']['bdf']
                raise ValueError(f'HIP backend has no native {architecture} code objects for {device}; '
                                 f'installed targets: {", ".join(sorted(coverage))}')
    # Use ggml's own PCI-bound helper, linked to this exact llama build. Backend
    # ordinal alone is never assumed to correspond to a sysfs enumeration index.
    helper=Path(runtime['bin'])/'vr-compute-devices'
    if not helper.is_file() and backend=='vulkan':helper=Path(runtime['bin'])/'vr-vulkan-devices'
    if not helper.is_file():raise ValueError('missing PCI-bound enumeration helper; build inference/vulkan_devices.cpp against this llama runtime as vr-compute-devices')
    result=subprocess.run([str(helper)],env=environment(runtime,backend),capture_output=True,text=True,timeout=15,check=True)
    found=[]
    for line in result.stdout.splitlines():
        values=line.split('\t')
        if len(values)==4:found.append(values)
    prefix = {'hip': 'ROCm', 'vulkan': 'Vulkan'}[backend]
    names = []
    for card in cards:
        bdf=card['identity']['bdf']
        rows = [row for row in found if row[1].lower() == bdf and re.fullmatch(prefix + '[0-9]+', row[0])]
        if len(rows)!=1:raise ValueError('runtime did not enumerate exactly one selected PCI device: '+bdf)
        if rows[0][0] in names:
            raise ValueError('runtime assigned the same device name to multiple PCI devices: ' + rows[0][0])
        names.append(rows[0][0])
    return names


def monitoring(paths,cards):
    from validation import stock
    from control.thermal import ThermalPolicy,SysfsSampler,KernelFaultMonitor
    states=[stock.load(p) for p in paths];samplers=[];policies=[]
    by_bdf={(s.get('binding') or {}).get('bdf'):s for s in states}
    if set(by_bdf)!={d['identity']['bdf'] for d in cards} or len(states)!=len(cards):raise ValueError('one independent --board-state for every selected GPU required')
    for card in cards:
        state=by_bdf[card['identity']['bdf']];device=stock.selected_device(state)
        if not stock.plan(state)['stock_baseline_complete']:raise ValueError('complete attended stock baseline before inference: '+state['board'])
        record=state['monitoring_policy']
        policies.append(ThermalPolicy.from_document(record['document'],state['board'],device.fingerprint()))
        samplers.append(SysfsSampler(device,record['tach'],KernelFaultMonitor(device.path.name)))
    class Group:
        maximum_age_s=min(p.maximum_age_s for p in policies)
        bindings = [by_bdf[card['identity']['bdf']]['binding'] for card in cards]
        def check(self,sample,now):
            for p,s in zip(policies,sample['devices']):p.check(s,now)
            return sample
    return lambda:{'devices':[s() for s in samplers],'monotonic':time.monotonic()},Group()


def process_identity(pid):
    try:
        fields=Path('/proc/'+str(pid)+'/stat').read_text().rsplit(')',1)[1].split()
        return None if fields[0]=='Z' else Path('/proc/sys/kernel/random/boot_id').read_text().strip()+':'+fields[19]
    except (OSError,IndexError):return None


def http(port,key,route,body=None):
    # Reuse the existing bounded loopback client. It explicitly disables
    # environment proxies so a private API key cannot be sent to a proxy host.
    from inference.llama_lab import request
    return request(port,key,route,body)


def status(root,name):
    path=root/name/'job.json'
    if not path.exists():return {'status':'STOPPED','name':name}
    job=read(path);alive=job.get('start_ticks') is not None and process_identity(job['pid'])==job['start_ticks']
    return {k:v for k,v in {**job,'status':'RUNNING' if alive else 'STOPPED','health':None}.items() if k!='api_key'}


def running_jobs(root):
    for directory in root.iterdir():
        if directory.is_symlink() or not directory.is_dir() or not (directory / 'job.json').is_file():
            continue
        job = status(root, directory.name)
        if job['status'] == 'RUNNING':
            yield job


def stop(root,name):
    with lock(root):
        job=status(root,name)
        if job['status']=='RUNNING':
            # Ask llama itself to finish before canceling its watchdog. The
            # watchdog remains armed for temperature, memory and parent failure.
            try:
                children=Path('/proc/'+str(job['pid'])+'/task/'+str(job['pid'])+'/children').read_text().split()
                for child in children:
                    nested=Path('/proc/'+child+'/task/'+child+'/children').read_text().split()
                    for target in nested:
                        if os.getpgid(int(target))!=int(child):continue
                        descriptor=os.pidfd_open(int(target))
                        try:signal.pidfd_send_signal(descriptor,signal.SIGTERM)
                        finally:os.close(descriptor)
                deadline=time.monotonic()+2
                while process_identity(job['pid'])==job['start_ticks'] and time.monotonic()<deadline:time.sleep(.05)
            except (OSError,AttributeError):pass
            if process_identity(job['pid'])==job['start_ticks']:os.kill(job['pid'],signal.SIGTERM)
            for _ in range(100):
                if process_identity(job['pid'])!=job['start_ticks']:break
                time.sleep(.1)
            else:raise ValueError('supervisor did not exit; inspect '+str(root/name)+' before retrying')
        owned=_OWNED_WORKERS.pop(job.get('pid'),None)
        if owned is not None:owned.wait(timeout=3)
    return status(root,name)


def memory_budget(model,args,cpu,model_bytes=None):
    from rocm.resources import memory_available
    available=memory_available()
    if available is None:raise ValueError('cannot determine available host RAM')
    reserve=args.host_reserve_mib*1024**2
    budget=(args.memory_mib*1024**2) if args.memory_mib else min(available-reserve,8*1024**3)
    if reserve<256*1024**2 or budget<256*1024**2 or budget>available-reserve:
        raise ValueError('workload memory budget plus host reserve exceeds available RAM')
    if cpu and (model.stat().st_size if model_bytes is None else model_bytes) + 256*1024**2 > budget:
        raise ValueError('CPU model weights plus runtime reserve exceed host RAM budget')
    return budget


def serve(root,args):
    backend=args.backend;runtime=runtime_for(root,backend);model=args.model.resolve(strict=True)
    model_files = benchmark_model_files(model)
    model_inventory = [{'path': str(path), 'sha256': digest(path)} for path in model_files]
    if args.context<256 or args.context>1048576 or not 1<=args.threads<=256 or not 1<=args.port<=65535:raise ValueError('invalid context, thread count or port')
    with socket.socket() as sock:
        sock.bind(('127.0.0.1',args.port))
    budget=memory_budget(model,args,backend=='cpu',sum(path.stat().st_size for path in model_files))
    cards=[] if backend=='cpu' else selected_devices(args.devices,backend)
    if backend!='cpu':
        if args.gpu_layers<1:raise ValueError('GPU backend needs positive GPU layer offload; select --backend cpu explicitly for CPU execution')
        monitoring(args.board_state,cards)
    names=runtime_names(runtime,backend,cards)
    addresses = [card['identity']['bdf'] for card in cards]
    if len(addresses) > 1 and args.split_mode == 'none':
        raise ValueError('multiple devices need a layer or row split')
    if args.tensor_split and args.split_mode == 'none':
        raise ValueError('tensor split weights need a layer or row split')
    if args.tensor_split:
        weights=[float(s) for s in args.tensor_split.split(',')]
        if len(weights)!=len(cards) or any(not 0<w<1e9 for w in weights):raise ValueError('one positive finite split weight per GPU required')
    batch, ubatch = getattr(args, 'batch', None), getattr(args, 'ubatch', None)
    if batch is None and ubatch is not None:
        raise ValueError('--ubatch requires --batch')
    if batch is not None:
        ubatch = min(batch, 512) if ubatch is None else ubatch
        if not 1 <= ubatch <= batch <= 16384:
            raise ValueError('require 1 <= --ubatch <= --batch <= 16384')
    with lock(root):
        if status(root,args.name)['status']=='RUNNING':raise ValueError('instance already running; choose --name or stop it first')
        current = read(root / ('runtime-' + backend + '.json'))
        if current != runtime:
            raise ValueError('runtime registration changed during server admission; retry')
        for job in running_jobs(root):
            claimed = job.get('device_bdfs')
            if claimed is None and job['backend'] != 'cpu':
                spec = read(Path(job['run']) / 'spec.json')
                claimed = [card['identity']['bdf'] for card in spec['devices']]
            collision = set(addresses).intersection(claimed or [])
            if collision:
                raise ValueError('GPU already serving instance ' + job['name'] + ': ' + ', '.join(sorted(collision)))
        directory=private(root/args.name)
        # Preserve previous logs/attempts; each invocation has its own directory.
        run=private(directory/('run-'+secrets.token_hex(6)))
        key=secrets.token_urlsafe(32);(run/'api-key').write_text(key);(run/'api-key').chmod(0o600)
        argv=[str(Path(runtime['bin'])/'llama-server'),'--host','127.0.0.1','--port',str(args.port),
              '--model',str(model),'--ctx-size',str(args.context),'--threads',str(args.threads),
              '--parallel',str(args.parallel),'--device',','.join(names) if names else 'none',
              '--gpu-layers',str(args.gpu_layers if names else 0),'--split-mode',args.split_mode]
        if not names:argv+=['--main-gpu','-1']
        if args.tensor_split:argv+=['--tensor-split',args.tensor_split]
        if getattr(args, 'kv_on_cpu', False):argv+=['--no-kv-offload']
        if batch is not None:argv+=['--batch-size',str(batch),'--ubatch-size',str(ubatch)]
        spec={'backend':backend,'runtime':runtime,'model':str(model),'model_sha256':model_inventory[0]['sha256'],
              'model_files':model_inventory,'argv':argv,
              'board_states':[str(p.resolve()) for p in args.board_state],'devices':cards,'timeout':args.timeout,
              'port':args.port,'run':str(run),'api_key':key,'name':args.name,'memory_limit_bytes':budget}
        save(run/'spec.json',spec)
        with (run/'supervisor.log').open('xb') as log:
            worker=subprocess.Popen([sys.executable,'-m','vegarevive','--state-dir',str(root),'_worker',str(run/'spec.json')],
                cwd=Path(__file__).resolve().parents[1],stdin=subprocess.DEVNULL,stdout=log,stderr=log,start_new_session=True)
        _OWNED_WORKERS[worker.pid]=worker
        job={'pid':worker.pid,'start_ticks':process_identity(worker.pid),'name':args.name,'backend':backend,'port':args.port,'memory_limit_bytes':budget,
             'run':str(run),'model':str(model),'api_key_file':str(run/'api-key'),'device_bdfs':addresses,
             'gpu_execution':'NOT_RUN' if backend=='cpu' else 'REQUIRES_OBSERVED_OFFLOAD'}
        try:
            save(directory/'job.json',job)
        except BaseException:
            worker.terminate()
            try:worker.wait(timeout=5)
            except subprocess.TimeoutExpired:
                worker.kill();worker.wait()
            _OWNED_WORKERS.pop(worker.pid,None)
            raise
    deadline=time.monotonic()+60
    try:
        while worker.poll() is None and time.monotonic()<deadline:
            try:
                if http(args.port,key,'/health').get('status')=='ok' and http(args.port,key,'/v1/models').get('data'):
                    if cards and not re.search(r'offloaded [1-9][0-9]*/[1-9][0-9]* layers to GPU',((run/'stdout.json').read_text(errors='replace')+(run/'stderr.log').read_text(errors='replace'))):
                        raise ControlError('server initialized without observed GPU layer offload; inspect '+str(run))
                    return {**status(root,args.name),'endpoint':'http://127.0.0.1:'+str(args.port)+'/v1'}
            except (OSError,ValueError):pass
            time.sleep(.2)
        raise ValueError('server startup failed or timed out; inspect '+str(run))
    except BaseException:
        stop(root,args.name);raise


def worker(root, path):
    spec=read(path);run=Path(spec['run']);canceled=False
    def cancel(*_):
        nonlocal canceled
        canceled=True
    signal.signal(signal.SIGTERM,cancel);signal.signal(signal.SIGINT,cancel)
    env=environment(spec['runtime'],spec['backend']);env['LLAMA_API_KEY']=spec['api_key']
    if spec['backend']!='cpu':
        from control.thermal import supervise
        with runtime_use(root, spec['backend']), gpu_workload(root, spec['devices']):
            sampler,policy=monitoring([Path(p) for p in spec['board_states']],spec['devices'])
            result = supervise(spec['argv'], spec['timeout'], sampler, policy, run,
                               canceled=lambda: canceled, output_limit=4*1024**2,
                               memory_limit_bytes=spec['memory_limit_bytes'], workload_env=env)
    else:
        from control.workloads import terminate
        with (run/'server.log').open('xb') as log:
            child=subprocess.Popen([sys.executable,'-m','control.thermal','--worker',str(os.getpid()),str(spec['timeout']),json.dumps(['/usr/bin/prlimit','--as='+str(spec['memory_limit_bytes']), '--',*spec['argv']])],env={**env,'PYTHONPATH':str(Path(__file__).resolve().parents[1])},cwd=run,stdin=subprocess.DEVNULL,stdout=log,stderr=log,start_new_session=True)
            start=time.monotonic()
            try:
                while child.poll() is None and not canceled and time.monotonic()-start<spec['timeout']:
                    if log.tell()>4*1024**2:break
                    time.sleep(.1)
            finally:terminate(child)
            result={'exit_code':child.returncode,'scope':'CPU_EXECUTION','gpu_execution':'NOT_RUN'}
    save(run/'result.json',result)


def benchmark_model_files(model):
    split = re.fullmatch(r'(.+)-(\d{5})-of-(\d{5})\.gguf', model.name)
    if split:
        prefix, start, total = split.groups()
        if int(start) != 1 or not 2 <= int(total) <= 64:
            raise ValueError('select the first GGUF shard in a set of two to 64 files')
        files = [model.with_name(f'{prefix}-{index:05d}-of-{total}.gguf') for index in range(1, int(total) + 1)]
    else:
        files = [model]
    for path in files:
        if not path.is_file():
            raise ValueError('missing local GGUF file: ' + str(path))
        with path.open('rb') as stream:
            if stream.read(4) != b'GGUF':
                raise ValueError('invalid local GGUF file: ' + str(path))
    return files


def benchmark(root, args):
    from benchmarks.community import WORKLOADS, configuration_arguments, number, verify_configuration

    gpu = args.backend != 'cpu'
    if args.suite and (args.prompt is not None or args.tokens is not None):
        raise ValueError('--suite cannot be combined with --prompt or --tokens')
    if args.suite:
        workloads = list(WORKLOADS.values())
    else:
        prompt = 512 if args.prompt is None else args.prompt
        generation = 128 if args.tokens is None else args.tokens
        workloads = [(prompt, 0), (0, generation)]
    workloads = [pair for pair in workloads if sum(pair)]
    if (not workloads or args.depth < 0
            or any(min(pair) < 0 or sum(pair) + args.depth > 1048576 for pair in workloads)
            or not 1 <= args.threads <= 256 or not 1 <= args.ubatch <= args.batch <= 16384):
        raise ValueError('invalid benchmark sizes, context depth or batch settings')
    layers = (999 if gpu else 0) if args.gpu_layers is None else args.gpu_layers
    if (gpu and not 1 <= layers <= 999) or (not gpu and layers != 0):
        raise ValueError('GPU benchmarks require positive offload and CPU benchmarks require zero GPU layers')
    weights = [float(value) for value in args.tensor_split.split(',')] if args.tensor_split else []
    if any(not 0.01 <= weight <= 1e6 for weight in weights):
        raise ValueError('tensor split weights must be finite and between 0.01 and 1000000')
    config = {'threads': args.threads, 'batch': args.batch, 'ubatch': args.ubatch,
              'gpu_layers': layers, 'flash_attention': args.flash_attention == 'on', 'split_mode': 'layer',
              'cache_type_k': args.cache_type_k, 'cache_type_v': args.cache_type_v, 'tensor_split': weights}

    runtime = runtime_for(root, args.backend)
    model = args.model.resolve(strict=True)
    files = benchmark_model_files(model)
    snapshots = [path.stat() for path in files]
    budget = memory_budget(model, args, not gpu, sum(row.st_size for row in snapshots))
    cards = selected_devices(args.devices, args.backend) if gpu else []
    if weights and len(weights) != len(cards):
        raise ValueError('one positive tensor split weight per selected GPU required')
    if gpu:
        sampler, policy = monitoring(args.board_state, cards)
    names = runtime_names(runtime, args.backend, cards)
    models = [{'file': path.name, 'bytes': snapshot.st_size, 'sha256': digest(path)}
              for path, snapshot in zip(files, snapshots)]
    directory = private(private(root/'benchmarks')/('bench-'+secrets.token_hex(6)))
    env = environment(runtime, args.backend)
    binary = str(Path(runtime['bin'])/'llama-bench')
    help_result = subprocess.run([binary, '--help'], env=environment(runtime, 'cpu'),
                                 capture_output=True, text=True, timeout=15, check=True)
    help_text = help_result.stdout + help_result.stderr
    sep = '/' if '<dev0/dev1/' in help_text else ','
    flash_syntax = 'on-off' if re.search(r'--flash-attn\s+<on\|off>', help_text) else '0-1'
    prompts = ','.join(str(p) for p, _ in workloads if p) or '0'
    generations = ','.join(str(g) for _, g in workloads if g) or '0'
    # llama-bench discards llama's offload logs unless verbose is enabled.
    command = [binary, '-m', str(model), '-p', prompts, '-n', generations, '-d', str(args.depth),
               '-r', str(args.repeats), '-o', 'json', '--verbose',
               *configuration_arguments(config, names, sep, flash_syntax)]
    if cards:
        from control.thermal import supervise
        # The existing supervisor owns cleanup, fault monitoring and its watchdog.
        with gpu_workload(root, cards):
            report = supervise(command, args.timeout, sampler, policy, directory,
                               output_limit=4*1024**2, memory_limit_bytes=budget, workload_env=env)
        save(directory/'supervision.json',report)
        if report['status']!='PASS' or report['cleanup']['status']!='PASS':raise ValueError('attended benchmark failed; inspect '+str(directory))
        data=report['result']
    else:
        result=subprocess.run(['/usr/bin/prlimit','--as='+str(budget),'--',*command],env=env,capture_output=True,timeout=args.timeout)
        if result.returncode:raise ValueError('benchmark failed: '+result.stderr.decode(errors='replace')[-2000:])
        data=json.loads(result.stdout);(directory/'stdout.json').write_bytes(result.stdout)
        (directory/'stderr.log').write_bytes(result.stderr)
    if not isinstance(data, list) or len(data) != len(workloads):
        raise ValueError('benchmark did not return exactly one row per workload')
    expected_backend = {'hip': 'ROCm', 'vulkan': 'Vulkan'}.get(args.backend)
    observed = set()
    for row in data:
        pair = (row['n_prompt'], row['n_gen'])
        if any(type(size) is not int for size in pair) or pair not in workloads or pair in observed:
            raise ValueError('benchmark returned an unexpected or duplicate workload')
        observed.add(pair)
        if row.get('model_filename') != str(model):
            raise ValueError('benchmark result model path differs from the selected model')
        if expected_backend and expected_backend not in row.get('backends', '').split(','):
            raise ValueError('benchmark result is missing the selected backend')
        verify_configuration(row, config, names, args.depth)
        samples = row['samples_ns']
        if not isinstance(samples, list) or len(samples) != args.repeats:
            raise ValueError('benchmark repetition count differs from requested settings')
        for sample in samples:
            number(sample, 'benchmark sample duration', positive=True)
    for path, snapshot in zip(files, snapshots):
        updated = path.stat()
        keys = ('st_dev', 'st_ino', 'st_size', 'st_mtime_ns', 'st_ctime_ns')
        if any(getattr(updated, key) != getattr(snapshot, key) for key in keys):
            raise ValueError('model file changed during the benchmark: ' + str(path))
    log = (directory/'stderr.log').read_text(errors='replace')
    offload = [[int(val) for val in pair] for pair in re.findall(r'offloaded ([0-9]+)/([0-9]+) layers to GPU', log)]
    if cards:
        if not offload or any(not 1 <= loaded <= total for loaded, total in offload):
            raise ValueError('no observed GPU offload; results not admitted')
    elif any(loaded for loaded, _ in offload):
        raise ValueError('unexpected GPU offload in CPU benchmark')
    record={'status':'PASS','scope':'GPU_BENCHMARK_EXECUTION' if cards else 'CPU_BENCHMARK',
            'backend':args.backend,'model_sha256':models[0]['sha256'],'model_files':models,'results':data,'command':command,
            'configuration':{**config, 'depth':args.depth, 'repeats':args.repeats},
            'benchmark_sha256':runtime['files'][binary], 'runtime_version':runtime['version'],
            'kernel_release':os.uname().release, 'stock_bindings':policy.bindings if cards else [],
            'observed_offloaded_layers':offload, 'log_sha256':digest(directory/'stderr.log'),
            'devices':[d['identity'] for d in cards],'energy':'UNAVAILABLE',
            'energy_reason':'upstream aggregate repetitions have no exact per-repeat power timestamps',
            'numerical_correctness':'NOT_TESTED_BY_LLAMA_BENCH','hardware_certification':'NOT_RUN'}
    save(directory/'benchmark.json',record)
    return {**record,'report':str(directory/'benchmark.json')}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--state-dir',type=Path,default=Path(os.environ.get('XDG_STATE_HOME',Path.home()/'.local/state'))/'vegarevive')
    sub=parser.add_subparsers(dest='command',required=True)
    sub.add_parser('doctor');sub.add_parser('devices')
    p=sub.add_parser('install');p.add_argument('--backend',choices=['cpu','hip','vulkan'],required=True);p.add_argument('--bin-dir',type=Path);p.add_argument('--ggml-source',type=Path);p.add_argument('--cache',type=Path);p.add_argument('--library-dir',action='append',type=Path,default=[])
    p.add_argument('--hip-backend',type=Path,help='register an experimental compiled HIP module after an isolated loader check')
    p=sub.add_parser('uninstall');p.add_argument('--backend',choices=['cpu','hip','vulkan'],required=True)
    p=sub.add_parser('serve');p.add_argument('--backend',choices=['cpu','hip','vulkan'],required=True);p.add_argument('--model',type=Path,required=True);p.add_argument('--devices',default='0');p.add_argument('--board-state',action='append',type=Path,default=[])
    p.add_argument('--name',default='default');p.add_argument('--port',type=int,default=8080);p.add_argument('--context',type=int,default=4096);p.add_argument('--threads',type=int,default=2);p.add_argument('--parallel',type=int,choices=range(1,17),default=1)
    p.add_argument('--gpu-layers',type=int,choices=range(0,1000),default=999,metavar='0..999');p.add_argument('--split-mode',choices=['none','layer','row'],default='layer');p.add_argument('--tensor-split');p.add_argument('--timeout',type=int,default=86400);p.add_argument('--memory-mib',type=int);p.add_argument('--host-reserve-mib',type=int,default=1024)
    p.add_argument('--kv-on-cpu',action='store_true');p.add_argument('--batch',type=int);p.add_argument('--ubatch',type=int)
    for name in ('status','stop'):
        p=sub.add_parser(name);p.add_argument('--name',default='default')
    p = sub.add_parser('benchmark')
    p.add_argument('--backend', choices=['cpu','hip','vulkan'], required=True)
    p.add_argument('--model', required=True, type=Path)
    p.add_argument('--threads', type=int, default=2)
    p.add_argument('--prompt', type=int, help='prompt tokens (default 512)')
    p.add_argument('--tokens', type=int, help='generation tokens (default 128)')
    p.add_argument('--suite', action='store_true', help='run PP512, PP2048, TG128 and TG512')
    p.add_argument('--depth', type=int, default=0, help='prefill this many context tokens before timing')
    p.add_argument('--batch', type=int, default=2048)
    p.add_argument('--ubatch', type=int, default=512)
    p.add_argument('--repeats', type=int, choices=range(3, 51), default=3, metavar='3..50')
    p.add_argument('--flash-attention', choices=['on','off'], default='off')
    for key in ('k', 'v'):
        p.add_argument('--cache-type-' + key, choices=['f16','f32','q8_0'], default='f16')
    p.add_argument('--gpu-layers', type=int)
    p.add_argument('--tensor-split', help='comma separated layer split weights for selected GPUs')
    p.add_argument('--timeout', type=int, default=600)
    p.add_argument('--devices', default='0')
    p.add_argument('--board-state', action='append', type=Path, default=[])
    p.add_argument('--memory-mib', type=int)
    p.add_argument('--host-reserve-mib', type=int, default=1024)
    for name in ('test','vram-test'):
        p=sub.add_parser(name);p.add_argument('--device',default='0');p.add_argument('--board-state',type=Path,required=True);p.add_argument('--hip-lab',type=Path,required=(name=='test'));p.add_argument('--hip-index',type=int,required=(name=='test'));p.add_argument('--vram-build',type=Path);p.add_argument('--coverage',type=int,choices=range(90,96),default=90)
    p=sub.add_parser('_worker',help=argparse.SUPPRESS);p.add_argument('spec',type=Path)
    args=parser.parse_args()
    try:
        root=private(args.state_dir)
        if hasattr(args,'name') and not re.fullmatch('[a-zA-Z0-9_-]{1,64}',args.name):raise ValueError('invalid instance name')
        if hasattr(args,'timeout') and not 0<args.timeout<=86400:raise ValueError('timeout must be 1..86400 seconds')
        if args.command=='install':result=install(root,args)
        elif args.command=='uninstall':result=uninstall(root,args.backend)
        elif args.command=='devices':result=devices()
        elif args.command=='doctor':
            result={'devices':devices(),'storage':{str(p):dict(zip(('total','used','free'),shutil.disk_usage(p))) for p in (Path('/'),root)},'docker':shutil.which('docker'),'podman':shutil.which('podman'),'host_changes':False}
        elif args.command=='serve':result=serve(root,args)
        elif args.command=='status':result=status(root,args.name)
        elif args.command=='stop':result=stop(root,args.name)
        elif args.command=='benchmark':
            with runtime_use(root,args.backend):
                result=benchmark(root,args)
        elif args.command=='_worker':worker(root,args.spec);return
        else:
            from validation import stock
            state=stock.load(args.board_state);selected=selected_devices(args.device,'hip')
            if len(selected)!=1 or state.get('binding',{}).get('bdf')!=selected[0]['identity']['bdf']:raise ValueError('selected device does not match board state')
            lab = args.hip_lab
            env = None
            if args.command == 'vram-test' and args.vram_build is None:
                source = Path(__file__).resolve().parents[1]
                if source.name == 'vegarevive' and source.parent.name == 'lib':
                    packaged = source.parents[1] / 'share/vegarevive/vram'
                    if packaged.is_dir():
                        args.vram_build = packaged
            if args.command == 'vram-test' and lab is None:
                if args.vram_build is None or not args.vram_build.is_dir():
                    raise ValueError('registered HIP VRAM testing requires an existing --vram-build directory')
                runtime = runtime_for(root, 'hip')
                providers = [Path(directory) for directory in runtime['libraries']
                             if str(Path(directory) / 'libamdhip64.so.7') in runtime['files']]
                if len(providers) != 1 or providers[0].name != 'lib':
                    raise ValueError('expected a single verified HIP provider in an isolated lib directory')
                lab = providers[0].parent
                env = environment(runtime, 'hip')
                if args.hip_index is None:
                    name, = runtime_names(runtime, 'hip', selected)
                    args.hip_index = int(name.removeprefix('ROCm'))
            if args.hip_index is None or not 0 <= args.hip_index <= 255:
                raise ValueError('an explicit or discovered HIP device index is required')
            # Stock runner already enforces device identity, prerequisites,
            # attended operation, cooling, telemetry and numerical evidence.
            command=[sys.executable,'-m','validation.stock','run',str(args.board_state),
                     'hip' if args.command=='test' else 'vram','--attended','--hip-lab',str(lab),
                     '--hip-index',str(args.hip_index)]
            if args.command=='vram-test':
                if args.vram_build is None:raise ValueError('--vram-build directory required')
                command+=['--vram-build',str(args.vram_build),'--vram-coverage',str(args.coverage)]
            with runtime_use(root, 'hip'), gpu_workload(root, selected):
                raise SystemExit(subprocess.call(command,cwd=Path(__file__).resolve().parents[1],env=env))
        print(json.dumps(result,indent=2,allow_nan=False))
    except (OSError,ValueError,KeyError,TypeError,ControlError,LabError,subprocess.SubprocessError) as error:parser.exit(2,'VegaRevive: '+str(error)+'\n')


if __name__=='__main__':main()
