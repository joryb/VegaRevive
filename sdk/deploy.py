"""Install and operate an attended VegaRevive commissioning distribution."""
import argparse
from contextlib import ExitStack
import json
import os
from pathlib import Path, PurePosixPath
import platform
import pwd
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import time

from control.sysfs import BDF, ControlError, inventory
from rocm.lab import LabError
from vegarevive import __main__ as cli

CORE = Path(__file__).resolve().parents[1]
APP = CORE.parents[1]
DEPENDENCIES = {
    'base': ('python3', 'pciutils', 'binutils'),
    'driver': ('kmod', 'linux-firmware'),
    'vulkan': ('libvulkan1', 'mesa-vulkan-drivers', 'libgomp1', 'libstdc++6'),
    'rocm': ('git', 'g++', 'libnuma1', 'libdrm-amdgpu1', 'libelf1t64', 'libzstd1'),
    'firmware': ('flashrom',),
    'diagnostics': ('ocl-icd-libopencl1', 'mesa-opencl-icd'),
}


def manifest(path):
    if path.is_symlink() or not path.is_file() or path.stat().st_size > 1024**2:
        raise ValueError('a bounded, regular deployment manifest is required')
    data = json.loads(path.read_text())
    if (data.get('schema') != 1 or not re.fullmatch(r'[0-9a-f]{40}', data.get('source_commit', ''))
            or not isinstance(data.get('features'), list)
            or not set(data['features']) <= DEPENDENCIES.keys()
            or not 1 <= len(data['files']) <= 2048):
        raise ValueError('invalid deployment manifest header')
    for name, row in data['files'].items():
        rel = PurePosixPath(name)
        if (rel.is_absolute() or not rel.parts or '..' in rel.parts or str(rel) != name or '\\' in name
                or row['mode'] not in (0o600, 0o700) or type(row['bytes']) is not int
                or not 0 <= row['bytes'] <= 1024**3 or not re.fullmatch(r'[0-9a-f]{64}', row['sha256'])):
            raise ValueError('invalid payload entry: ' + name)
    return data


def verify_files(root, data, *, hashes=True, installed=False):
    seen = set()
    for path in root.rglob('*'):
        relative = path.relative_to(root).as_posix()
        mode = path.lstat().st_mode
        if stat.S_ISDIR(mode):
            continue
        if installed and relative == 'DEPLOYMENT.json' and stat.S_ISREG(mode):
            continue
        if (installed and stat.S_ISREG(mode) and relative.startswith('lib/vegarevive/')
                and path.parent.name == '__pycache__' and path.suffix == '.pyc'):
            continue
        if not stat.S_ISREG(mode) or relative not in data['files']:
            raise ValueError('unexpected deployment payload: ' + relative)
        row = data['files'][relative]
        if hashes and (path.stat().st_size != row['bytes'] or cli.digest(path) != row['sha256']):
            raise ValueError('deployment payload checksum differs: ' + relative)
        seen.add(relative)
    if hashes and seen != data['files'].keys():
        raise ValueError('deployment payload has missing files')


def bundled_file(name):
    """Use a validated release file when running from an installed package."""
    metadata = APP / 'DEPLOYMENT.json'
    if not metadata.is_file() or CORE != APP / 'lib/vegarevive':
        return None
    row = manifest(metadata)['files'].get(name)
    if row is None:
        return None
    path = APP / name
    if (any(p.is_symlink() for p in (path, *path.parents)) or not path.is_file()
            or path.stat().st_size != row['bytes'] or cli.digest(path) != row['sha256']):
        raise ValueError('installed file changed; repair the deployment: ' + name)
    return path


def host():
    os_release = platform.freedesktop_os_release()
    modinfo = shutil.which('modinfo')
    module = subprocess.run([modinfo, '-n', 'amdgpu'], text=True, capture_output=True, timeout=10) if modinfo else None
    return {'os': os_release.get('ID'), 'version': os_release.get('VERSION_ID'),
            'machine': platform.machine(), 'kernel': platform.release(), 'gpus': inventory(),
            'amdgpu': {'module': module.stdout.strip() if module and module.returncode == 0 else None,
                       'loaded': Path('/sys/module/amdgpu').is_dir()}}


def packages(features):
    names = sorted({name for feature in ('base', *features) for name in DEPENDENCIES[feature]})
    result = subprocess.run(['dpkg-query', '-W', '-f=${Package}\t${Status}\t${Version}\n', *names],
                            text=True, capture_output=True, timeout=20)
    versions = {}
    for row in result.stdout.splitlines():
        name, status, version = row.split('\t')
        if status == 'install ok installed':
            versions[name] = version
    return versions, sorted(set(names) - versions.keys())


def operator():
    if os.geteuid():
        return None
    name = os.environ.get('SUDO_USER')
    if not name:
        raise ValueError('run as an unprivileged operator or use sudo from that account')
    person = pwd.getpwnam(name)
    if not person.pw_uid or str(person.pw_uid) != os.environ.get('SUDO_UID'):
        raise ValueError('sudo operator identity could not be verified')
    return person


def log(prefix, action, report):
    directory = cli.private(prefix / 'logs')
    target = directory / f'{time.time_ns()}-{action}.json'
    cli.save(target, report)
    return str(target)


def install(args):
    bundle = args.bundle.absolute()
    data = manifest(bundle / 'DEPLOYMENT.json')
    payload = bundle / 'payload'
    if not payload.is_dir() or payload.is_symlink():
        raise ValueError('missing regular extracted payload directory')
    verify_files(payload, data)
    environment = host()
    if (environment['os'], environment['version'], environment['machine']) != ('ubuntu', '24.04', 'x86_64'):
        raise ValueError('compiled Linux payload requires Ubuntu 24.04 x86_64')
    versions, missing = packages(data['features'])
    prefix = args.prefix.absolute()
    if ('..' in prefix.parts or prefix in (Path('/'), Path('/srv'), Path('/usr'), Path('/opt'))
            or any(p.is_symlink() for p in (prefix, *prefix.parents))
            or prefix == bundle or prefix.is_relative_to(bundle) or bundle.is_relative_to(prefix)):
        raise ValueError('choose a dedicated independent operator prefix without symlinks')
    plan = {'status': 'PLAN', 'prefix': str(prefix), 'component': data['component'],
            'source_commit': data['source_commit'], 'host': environment, 'installed_dependencies': versions,
            'missing_dependencies': missing, 'existing_installation': (prefix / 'app').exists(),
            'payload_bytes': sum(r['bytes'] for r in data['files'].values()),
            'required_access': ['render', 'video', 'systemd-journal'], 'physical_validation': 'NOT_RUN'}
    if args.dry_run:
        return plan
    person = operator()
    uid = person.pw_uid if person else os.geteuid()
    if prefix.exists() and (not prefix.is_dir() or prefix.stat().st_uid != uid or prefix.stat().st_mode & 0o077):
        raise ValueError('prefix must be private and owned by the installing operator')
    if args.system_deps and missing:
        if person is None:
            raise ValueError('--system-deps requires sudo; missing: ' + ', '.join(missing))
        subprocess.run(['/usr/bin/apt-get', 'install', '-y', '--no-install-recommends', '--no-remove', *missing],
                       check=True, timeout=1800)
        versions, missing = packages(data['features'])
    if args.system_deps and 'driver' in data['features'] and not environment['amdgpu']['module']:
        if person is None:
            raise ValueError('sudo is required to restore the running kernel’s Ubuntu modules')
        release = environment['kernel']
        if not re.fullmatch(r'[0-9][0-9A-Za-z.+-]+', release):
            raise ValueError('unexpected running Ubuntu kernel ABI')
        extra = 'linux-modules-extra-' + release
        available = subprocess.run(['/usr/bin/apt-cache', 'show', extra], capture_output=True, timeout=20)
        if available.returncode != 0 or not available.stdout:
            raise ValueError('Ubuntu modules for the exact running kernel ABI are unavailable: ' + extra)
        subprocess.run(['/usr/bin/apt-get', 'install', '-y', '--no-install-recommends', '--no-remove', extra],
                       check=True, timeout=1800)
        environment = host()
        plan['host'] = environment
    if args.grant_gpu_access:
        if person is None:
            raise ValueError('--grant-gpu-access requires sudo')
        subprocess.run(['/usr/sbin/usermod', '-aG', 'render,video,systemd-journal', person.pw_name], check=True)
        plan['access_change'] = 'new login required for supplementary groups'
    if not prefix.exists():
        prefix.mkdir(mode=0o700, parents=False)
        if person:
            os.chown(prefix, uid, person.pw_gid)
    if person:
        os.initgroups(person.pw_name, person.pw_gid)
        os.setgid(person.pw_gid)
        os.setuid(uid)
        os.environ.update(HOME=person.pw_dir, USER=person.pw_name, LOGNAME=person.pw_name)
    state = cli.private(prefix / 'state')
    destination = prefix / 'app'
    try:
        with cli.lock(state), ExitStack() as locks:
            if any(cli.running_jobs(state)):
                raise ValueError('stop VegaRevive workloads before installing or repairing this prefix')
            for backend in ('vulkan', 'hip', 'cpu'):
                locks.enter_context(cli.runtime_use(state, backend, removing=True))
            if destination.exists():
                if destination.is_symlink() or not destination.is_dir():
                    raise ValueError('deployment destination must be a regular directory')
                installed = manifest(destination / 'DEPLOYMENT.json')
                if installed['component'] != data['component']:
                    raise ValueError('use a different prefix for a different component package')
                verify_files(destination, installed, hashes=not args.repair, installed=True)
                if installed != data and not args.repair:
                    raise ValueError('use --repair with the replacement package or choose a new prefix')
            if not destination.exists() or args.repair:
                with tempfile.TemporaryDirectory(prefix='.install-', dir=prefix) as temporary:
                    staged = Path(temporary) / 'app'
                    staged.mkdir(mode=0o700)
                    for name, row in data['files'].items():
                        target = staged / name
                        target.parent.mkdir(parents=True, exist_ok=True)
                        shutil.copyfile(payload / name, target)
                        target.chmod(row['mode'])
                    verify_files(staged, data)
                    cli.save(staged / 'DEPLOYMENT.json', data)
                    previous = Path(temporary) / 'previous'
                    if destination.exists():
                        destination.rename(previous)
                    try:
                        staged.rename(destination)
                    except OSError:
                        if previous.exists():
                            previous.rename(destination)
                        raise
        plan.update(status='INSTALLED', command=str(destination / 'bin/vegarevive'),
                    missing_dependencies=missing, installed_dependencies=versions)
        if 'vulkan' in data['features'] and not set(missing).intersection(DEPENDENCIES['vulkan']):
            if args.repair and (state / 'runtime-vulkan.json').exists():
                try:
                    cli.runtime_for(state, 'vulkan')
                except (OSError, ValueError):
                    cli.uninstall(state, 'vulkan')
            plan['vulkan'] = run_operator(destination, 'install', '--backend', 'vulkan',
                                          '--bin-dir', str(destination / 'share/vegarevive/llama-vulkan'))
        if args.with_rocm:
            if 'rocm' not in data['features']:
                raise ValueError('this component does not include ROCm acquisition configuration')
            blockers = sorted(set(missing).intersection(DEPENDENCIES['rocm']))
            if blockers:
                raise ValueError('resolve missing packages before staging ROCm: ' + ', '.join(blockers))
            plan['rocm'] = run_operator(destination, 'install', '--backend', 'hip', '--cache', str(prefix / 'cache'))
        if missing:
            plan['status'] = 'INSTALLED_DEPENDENCIES_PENDING'
        if 'driver' in data['features'] and not environment['amdgpu']['module']:
            plan['status'] = 'INSTALLED_DRIVER_MODULE_PENDING'
        plan['log'] = log(prefix, 'install', plan)
        return plan
    except (OSError, ValueError, ControlError, subprocess.SubprocessError) as exc:
        plan.update(status='FAIL', error=str(exc))
        raise ValueError(f'{exc}; installation log: {log(prefix, "install", plan)}') from exc


def cli_env():
    return {**os.environ, 'PYTHONDONTWRITEBYTECODE': '1'}


def run_operator(app, *args):
    result = subprocess.run([str(app / 'bin/vegarevive'), '--state-dir', str(app.parent / 'state'), *args],
                            capture_output=True, text=True, env=cli_env(), timeout=7200)
    if result.returncode:
        raise ValueError(result.stderr.strip() or 'runtime setup failed')
    return json.loads(result.stdout)


def uninstall(prefix):
    if os.geteuid() == 0:
        raise ValueError('run uninstall as the installing operator')
    if any(p.is_symlink() for p in (prefix, *prefix.parents, prefix / 'app')):
        raise ValueError('installation paths must not traverse symlinks')
    cli.private(prefix)
    app = prefix / 'app'
    data = manifest(app / 'DEPLOYMENT.json')
    verify_files(app, data, hashes=False, installed=True)
    state = cli.private(prefix / 'state')
    with cli.lock(state):
        if any(cli.running_jobs(state)):
            raise ValueError('stop VegaRevive workloads before uninstalling')
        with ExitStack() as locks:
            for backend in ('vulkan', 'hip', 'cpu'):
                locks.enter_context(cli.runtime_use(state, backend, removing=True))
            for backend in ('vulkan', 'hip', 'cpu'):
                cli.remove_registered_runtime(state, backend)
            shutil.rmtree(app)
    return {'status': 'UNINSTALLED', 'prefix': str(prefix), 'cache_logs_models_and_evidence': 'RETAINED'}


def diagnostic(collect_logs=False):
    from validation.topology import discover
    result = host()
    result['topology'] = discover()
    result['physical_validation'] = 'NOT_RUN'
    if collect_logs:
        journal = subprocess.run(['journalctl', '-k', '-b', '-n', '250', '--no-pager', '-o', 'short-monotonic'],
                                 capture_output=True, text=True, timeout=15)
        result['kernel_log'] = {'accessible': journal.returncode == 0 and 'not seeing messages' not in journal.stderr,
                                'messages': [line for line in journal.stdout.splitlines()
                                             if re.search(r'amdgpu|kfd|\baer\b|iommu|pcie', line, re.I)],
                                'error': journal.stderr.strip() or None}
    return result


def workload(action, args):
    from validation import stock

    state = cli.private(APP.parent / 'state')
    if action == 'verify-rocm' and args.collectives:
        return collectives(state, args.board_state)
    if len(args.board_state) != 1:
        raise ValueError('select one qualified board for this test')
    board = args.board_state[0].absolute()
    binding = stock.load(board)['binding']
    bdf = (binding or {}).get('bdf', '')
    if not BDF.fullmatch(bdf):
        raise ValueError('board state must first be bound to the live PCI device')
    options = []
    if action == 'verify-vulkan':
        stage = 'vulkan'
        cards = cli.selected_devices(bdf, 'vulkan')
    else:
        stage = 'hip' if action == 'verify-rocm' else f'thermal_{args.seconds}s' if args.seconds != 1800 else 'thermal_30m'
        cards = cli.selected_devices(bdf, 'hip')
        runtime = cli.runtime_for(state, 'hip')
        providers = [Path(p) for p in runtime['libraries'] if str(Path(p) / 'libamdhip64.so.7') in runtime['files']]
        if len(providers) != 1 or providers[0].name != 'lib':
            raise ValueError('expected one isolated HIP runtime library directory')
        name, = cli.runtime_names(runtime, 'hip', cards)
        options = ['--hip-lab', str(providers[0].parent), '--hip-index', name.removeprefix('ROCm')]
        if action == 'verify-rocm' and args.transfers:
            stage = 'transfers'
            binary = bundled_file('share/vegarevive/collectors/hip-transfers')
            if binary is None:
                raise ValueError('select a release containing the compiled transfer collector')
            options += ['--transfer-binary', str(binary), '--transfer-sha256', cli.digest(binary)]
            for provider in runtime['libraries']:
                options += ['--library-dir', provider]
        if action == 'stress-test':
            build = bundled_file('share/vegarevive/stability/gfx900-stability')
            if build is None:
                raise ValueError('select a release containing the compiled stability collector')
            options += ['--stability-build', str(build.parent)]
    with cli.runtime_use(state, 'vulkan' if action == 'verify-vulkan' else 'hip'), cli.gpu_workload(state, cards):
        return subprocess.call([sys.executable, '-m', 'validation.stock', 'run', str(board),
                                stage, '--attended', *options], env=cli_env(), cwd=CORE)


def collectives(state, boards):
    from control.thermal import supervise
    from validation import stock

    if not 2 <= len(boards) <= 4 or os.geteuid() == 0:
        raise ValueError('run attended RCCL validation as an operator with two to four Stock board states')
    addresses = []
    for board in boards:
        qualified = stock.load(board)
        stock.selected_device(qualified)
        if any(stage not in qualified['passed'] for stage in (*stock.REQUIRED_STOCK, 'vram', 'transfers')):
            raise ValueError('complete independent Stock, VRAM and transfer qualification first: ' + str(board))
        addresses.append(qualified['binding']['bdf'])
    cards = cli.selected_devices(','.join(addresses), 'hip')
    with cli.runtime_use(state, 'hip'), cli.gpu_workload(state, cards):
        runtime = cli.runtime_for(state, 'hip')
        names = cli.runtime_names(runtime, 'hip', cards)
        sampler, policy = cli.monitoring(boards, cards)
        binary = bundled_file('share/vegarevive/collectors/rccl-probe')
        if binary is None or not any(Path(name).name == 'librccl.so.1' for name in runtime['files']):
            raise ValueError('the compiled RCCL collector and a verified isolated RCCL runtime are required')
        run = cli.private(cli.private(state / 'benchmarks') / f'rccl-{time.time_ns()}')
        command = [sys.executable, '-m', 'hip.collectors', str(binary), '--sha256', cli.digest(binary),
                   '--inherit-supervision', '--output', str(run / 'collector')]
        for directory in runtime['libraries']:
            command += ['--library-dir', directory]
        for name, address in zip(names, addresses):
            command += ['--device', name.removeprefix('ROCm'), address]
        result = supervise(command, 180, sampler, policy, run, output_limit=1024**2,
                           workload_env={**cli_env(), 'PYTHONPATH': str(CORE)})
        cli.save(run / 'supervision.json', result)
        print(json.dumps({'status': result['status'], 'devices': addresses, 'output': str(run),
                          'physical_certification': 'NOT_RUN'}, indent=2))
        return 0 if result['status'] == 'PASS' and result['cleanup']['status'] == 'PASS' else 2


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='action', required=True)
    setup = sub.add_parser('install')
    setup.add_argument('--bundle', required=True, type=Path)
    setup.add_argument('--prefix', type=Path, default=Path('/srv/vega'))
    for option in ('dry-run', 'repair', 'system-deps', 'grant-gpu-access', 'with-rocm'):
        setup.add_argument('--' + option, action='store_true')
    remove = sub.add_parser('uninstall')
    remove.add_argument('--prefix', type=Path, default=APP.parent)
    for action in ('diagnose', 'collect-logs'):
        sub.add_parser(action).add_argument('--output', type=Path)
    for action in ('verify-rocm', 'verify-vulkan', 'stress-test'):
        runner = sub.add_parser(action)
        runner.add_argument('--board-state', type=Path, action='append', required=True)
        if action == 'stress-test':
            runner.add_argument('--seconds', type=int, choices=(10, 60, 1800), default=10)
        elif action == 'verify-rocm':
            modes = runner.add_mutually_exclusive_group()
            modes.add_argument('--transfers', action='store_true')
            modes.add_argument('--collectives', action='store_true')
    for action in ('benchmark-single', 'benchmark-multi'):
        runner = sub.add_parser(action)
        runner.add_argument('--devices', required=True)
        runner.add_argument('--board-state', action='append', type=Path, required=True)
        runner.add_argument('--model', type=Path, required=True)
        runner.add_argument('--backend', choices=('hip', 'vulkan'), default='vulkan')
        runner.add_argument('--memory-mib', type=int)
    args = parser.parse_args()
    try:
        if args.action == 'install':
            result = install(args)
        elif args.action == 'uninstall':
            result = uninstall(args.prefix.absolute())
        elif args.action in ('diagnose', 'collect-logs'):
            result = diagnostic(args.action == 'collect-logs')
            if args.output:
                fd = os.open(args.output, os.O_EXCL | os.O_CREAT | os.O_WRONLY, 0o600)
                with os.fdopen(fd, 'w') as out:
                    json.dump(result, out, indent=2, allow_nan=False)
        elif args.action.startswith('benchmark-'):
            count = len(args.devices.split(','))
            if count != len(args.board_state) or (count == 1) != (args.action == 'benchmark-single'):
                raise ValueError('supply one independent Stock board state per selected GPU')
            command = ['benchmark', '--suite', '--backend', args.backend, '--devices', args.devices,
                       '--model', str(args.model)]
            for state in args.board_state:
                command += ['--board-state', str(state)]
            if args.memory_mib is not None:
                command += ['--memory-mib', str(args.memory_mib)]
            result = run_operator(APP, *command)
        else:
            raise SystemExit(workload(args.action, args))
        print(json.dumps(result, indent=2, allow_nan=False))
    except (ControlError, LabError, KeyError, OSError, ValueError, TypeError, subprocess.SubprocessError) as exc:
        parser.exit(2, f'VegaRevive deployment: {exc}\n')


if __name__ == '__main__':
    main()
