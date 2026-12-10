"""Attended, independently bound Stock MI25-A/MI25-B qualification.

No imported record authorizes firmware or runtime writes. This orchestrator
reuses original backup verification and named numerical collectors. It never
accepts arbitrary commands and never flashes, installs drivers or tunes hardware.
"""

import argparse
from datetime import datetime, timezone
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import signal
import stat
import sys
import time

from control.admission import bounded_bytes, regular_file, strict_json
from control.sysfs import ControlError, PCI_ROOT, device_at, inventory, read
from control.thermal import KernelFaultMonitor, SysfsSampler, ThermalPolicy, supervise
from control.trial import lock
from firmware.patcher.__main__ import backup as archive_backup
from firmware.parser.__main__ import read_rom
from validation.hardware import PROJECT, pass_h01, save_state
from validation.qualify import capture_inventory, host_identity, validate_result

STAGES = {
    'board': (), 'power_cooling': ('board',), 'backup': ('power_cooling',),
    'pci': ('backup',), 'driver': ('pci',), 'vram': ('driver',), 'hip': ('driver',),
    'vulkan': ('hip',), 'opencl': ('vulkan',), 'blas': ('opencl',), 'torch': ('blas',),
    'thermal_10s': ('torch',), 'thermal_60s': ('thermal_10s',), 'thermal_30m': ('thermal_60s',),
    'inference': ('thermal_30m','vram'), 'transfers': ('thermal_30m','vram'),
    'thermal_2h': ('thermal_30m',), 'thermal_8h': ('thermal_2h',), 'thermal_24h': ('thermal_8h',),
}
DURATIONS = {'thermal_10s': 10, 'thermal_60s': 60, 'thermal_30m': 1800,
             'thermal_2h': 7200, 'thermal_8h': 28800, 'thermal_24h': 86400}
REQUIRED_STOCK = ('hip', 'vulkan', 'opencl', 'blas', 'torch', 'thermal_30m')
BOARD_IDS = tuple('MI25-'+letter for letter in 'ABCDEFGH')


def stamp():
    return datetime.now(timezone.utc).isoformat()


def digest(path, limit=8 * 1024**2):
    with regular_file(path) as stream:
        return sha256(bounded_bytes(stream, limit)).hexdigest()


def document(path, limit=8 * 1024**2):
    with regular_file(path) as stream:
        return strict_json(bounded_bytes(stream, limit))


def private_directory(directory):
    directory = Path(directory).absolute()
    if '..' in directory.parts or any(parent.is_symlink() for parent in (directory, *directory.parents)):
        raise ControlError('state and evidence paths cannot traverse symbolic links')
    if directory == PROJECT or directory.is_relative_to(PROJECT):
        raise ControlError('keep physical board records and backups outside the source repository')
    info = directory.lstat()
    if not stat.S_ISDIR(info.st_mode) or info.st_uid != os.geteuid() or info.st_mode & 0o077:
        raise ControlError('caller-owned private state directory required')
    return directory


def create(directory, board, serial, manufacturing, pcb_color, operator):
    if board not in BOARD_IDS or any(not isinstance(v, str) or not v.strip() or len(v) > 256
                                             for v in (serial, manufacturing, pcb_color, operator)):
        raise ControlError('board designation, unique serial, manufacturing ID, PCB color and operator required')
    directory = Path(directory).absolute()
    if directory.exists() or directory.is_symlink() or directory == PROJECT or directory.is_relative_to(PROJECT):
        raise ControlError('choose a new board-state directory outside the repository')
    directory.mkdir(mode=0o700)
    private_directory(directory)
    state = {'schema': 1, 'board': board, 'serial': serial, 'manufacturing_id': manufacturing,
             'pcb_color': pcb_color, 'operator': operator, 'created_at': stamp(),
             'binding': None, 'backup': None, 'monitoring_policy': None, 'passed': {}, 'attempts': [],
             'physical_certification': 'NOT_RUN', 'firmware_write_authority': False, 'runtime_write_authority': False}
    update(directory, state, 'board', {'status': 'PASS', 'scope': 'operator_attested_board_identity',
                                     'physical_authenticity': 'independent operator review required'})
    return state


def load(directory):
    directory = private_directory(directory)
    state = document(directory / 'state.json')
    if (state.get('schema') != 1 or state.get('board') not in BOARD_IDS or
            not isinstance(state.get('passed'), dict) or not isinstance(state.get('attempts'), list) or
            not isinstance(state.get('serial'), str) or not state['serial'].strip()):
        raise ControlError('invalid Stock board state')
    for key, pointer in state['passed'].items():
        if key not in STAGES or not isinstance(pointer, dict) or set(pointer) != {'file', 'sha256'}:
            raise ControlError('invalid stage pointer')
        if not re.fullmatch(r'attempt-[0-9]{5}\.json', pointer['file']):
            raise ControlError('stage evidence filename is invalid')
        file = directory / pointer['file']
        if digest(file) != pointer['sha256']:
            raise ControlError('stage evidence digest differs')
        result = document(file)
        if (result.get('stage') != key or result.get('status') != 'PASS' or result.get('board') != state['board']
                or result.get('serial') != state['serial']):
            raise ControlError('stage pointer does not match its evidence')
        if key not in ('board', 'power_cooling', 'backup') and result.get('binding') != state.get('binding'):
            raise ControlError('stage evidence belongs to another live binding')
        if any(dep not in state['passed'] for dep in STAGES[key]):
            raise ControlError('qualified stage has a missing prerequisite')
        if key in ('inference', 'transfers', 'vram', 'hip', 'vulkan', 'opencl', 'blas', 'torch', *DURATIONS):
            runs = result.get('runs')
            if not isinstance(runs, list) or not runs or len(runs) > 16:
                raise ControlError('completed execution stage lacks its collector evidence')
            for run in runs:
                if not isinstance(run, dict) or not re.fullmatch(r'work-[0-9]{5}-[0-9]{5}', run.get('directory', '')):
                    raise ControlError('collector evidence path is invalid')
                work = directory / run['directory']
                if work.is_symlink() or run.get('telemetry_file') != 'telemetry.jsonl.gz':
                    raise ControlError('collector evidence directory or telemetry path is invalid')
                if (digest(work / 'stdout.json') != run.get('stdout_sha256') or
                        digest(work / 'telemetry.jsonl.gz', 64 * 1024**2) != run.get('telemetry_sha256')):
                    raise ControlError('collector output or telemetry evidence changed')
                replay = {'status': run['status'], 'exit_code': 0, 'cleanup': run['cleanup'],
                          'result': document(work / 'stdout.json')}
                if not numerical_result(key, replay, state['binding']['bdf'],
                                        inference_backend=result.get('inference_backend', 'vulkan')):
                    raise ControlError('collector evidence does not reproduce its numerical admission')
    if 'backup' in state['passed']:
        original(state)
    # Imported claims never become runtime-control admission or certification.
    state.update(physical_certification='NOT_RUN', firmware_write_authority=False, runtime_write_authority=False)
    return state


def update(directory, state, stage, report):
    if stage not in STAGES or report.get('status') not in ('PASS', 'FAIL', 'BLOCKED', 'NOT_RUN', 'CANCELED', 'TIMEOUT'):
        raise ControlError('known stage and explicit result required')
    invalid = {stage}
    for key, deps in STAGES.items():
        if invalid.intersection(deps):
            invalid.add(key)
    for key in invalid:
        state['passed'].pop(key, None)
    index = len(state['attempts']) + 1
    if index > 99999:
        raise ControlError('board attempt budget exhausted')
    report = {**report, 'stage': stage, 'board': state['board'], 'serial': state['serial'],
              'binding': state.get('binding'), 'recorded_at': stamp(),
              'physical_certification': 'NOT_RUN', 'firmware_write_authority': False, 'runtime_write_authority': False}
    name = f'attempt-{index:05d}.json'
    with (directory / name).open('x') as target:
        json.dump(report, target, indent=2, allow_nan=False)
        target.write('\n')
    pointer = {'file': name, 'sha256': digest(directory / name)}
    state['attempts'].append(pointer)
    if report['status'] == 'PASS':
        state['passed'][stage] = pointer
    save_state(directory / 'state.json', state)
    return report


def require(state, stage):
    missing = [key for key in STAGES[stage] if key not in state['passed']]
    if missing:
        raise ControlError('missing Stock prerequisites: ' + ', '.join(missing))


def cooling_intake(directory, state, args):
    require(state, 'power_cooling')
    if not all(getattr(args, name, False) for name in ('psu_verified', 'connectors_verified', 'forced_airflow', 'attended')):
        raise ControlError('attended PSU, exact power connectors and forced-airflow inspection required')
    return update(directory, state, 'power_cooling', {'status': 'PASS', 'scope': 'operator_attested_physical_inspection',
                  'psu_verified': True, 'connectors_verified': True, 'forced_airflow': True,
                  'airflow_thermal_capacity': 'NOT_RUN until progressive measured workloads'})


def backup_intake(directory, state, args):
    require(state, 'backup')
    if not args.independent_reads or not args.programmer_voltage_verified or not args.recovery_verified:
        raise ControlError('independent physical reads, verified programmer/chip voltage and independent recovery required')
    archive = Path(args.archive).absolute()
    if archive == PROJECT or archive.is_relative_to(PROJECT) or any(p.is_symlink() for p in (archive, *archive.parents)):
        raise ControlError('archive must be outside source and cannot traverse symbolic links')
    result = archive_backup(args.reads, state['board'], archive, args.chip_model, args.chip_bytes)
    state['backup'] = {'archive': str(archive), 'firmware_sha256': result['sha256'], 'bytes': result['bytes'],
                       'manifest_sha256': digest(archive / 'manifest.json')}
    return update(directory, state, 'backup', {'status': 'PASS', 'scope': 'three distinct matching files; physical independence operator-attested',
                  'backup': state['backup'], 'spi_chip': result['spi_chip']})


def original(state):
    evidence = state.get('backup')
    if not isinstance(evidence, dict):
        raise ControlError('board-specific original backup is missing')
    archive = Path(evidence['archive'])
    if any(p.is_symlink() for p in (archive, *archive.parents)):
        raise ControlError('original archive cannot traverse symbolic links')
    if digest(archive / 'manifest.json') != evidence['manifest_sha256']:
        raise ControlError('original manifest changed')
    metadata = document(archive / 'manifest.json')
    raw, report = read_rom(archive / 'original.rom')
    if (report['sha256'] != evidence['firmware_sha256'] or len(raw) != evidence['bytes'] or
            metadata['board_label'] != state['board'] or metadata['sha256'] != report['sha256']):
        raise ControlError('original ROM differs from the independently recorded board backup')
    return evidence['firmware_sha256']


def bind_inventory(directory, state, bdf):
    require(state, 'pci')
    spi = original(state)
    device = device_at(PCI_ROOT, bdf)
    observed = capture_inventory(device)
    if observed['identity']['device'] != '0x6860' or not pass_h01(observed):
        raise ControlError('an initialized native Stock MI25 with assigned BAR memory is required')
    binding = {'bdf': bdf, 'fingerprint': device.fingerprint(), 'firmware_sha256': spi,
               'kernel': os.uname().release, 'boot_id': read(Path('/proc/sys/kernel/random/boot_id'))}
    if state['binding'] is not None and any(state['binding'].get(key) != binding[key] for key in
                                            ('fingerprint', 'firmware_sha256')):
        raise ControlError('state belongs to a different physical card or firmware; retain it and start a new record')
    state['binding'] = binding
    return update(directory, state, 'pci', {'status': 'PASS', 'scope': 'live_stock_pci_inventory', 'inventory': observed,
                  'stock_image_selection': 'operator-controlled original; active full SPI identity not independently reread'})


def selected_device(state):
    binding = state.get('binding')
    if not isinstance(binding, dict) or original(state) != binding.get('firmware_sha256'):
        raise ControlError('live board binding and verified original are required')
    device = device_at(PCI_ROOT, binding['bdf'])
    if (device.fingerprint() != binding['fingerprint'] or os.uname().release != binding['kernel'] or
            read(Path('/proc/sys/kernel/random/boot_id')) != binding.get('boot_id')):
        raise ControlError('device, kernel or boot identity changed; repeat the explicit PCI and subsequent live qualification stages')
    return device


def driver_intake(directory, state):
    require(state, 'driver')
    device = selected_device(state)
    host, observed = host_identity(), capture_inventory(device)
    from control.access import accessible
    if not accessible(observed,hip=True):
        raise ControlError('unprivileged KFD and the selected device render node must be readable and writable')
    return update(directory, state, 'driver', {'status': 'PASS', 'scope': 'live_device_permissions',
                                             'host': host, 'device': observed})


def monitoring_intake(directory, state, policy_path, tach):
    require(state, 'hip')
    device = selected_device(state)
    raw = document(policy_path, 64 * 1024)
    policy = ThermalPolicy.from_document(raw, state['board'], device.fingerprint())
    sampler = SysfsSampler(device, tach, KernelFaultMonitor(device.path.name))
    sample = policy.check(sampler(), time.monotonic())
    canonical = sha256(json.dumps(raw, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()).hexdigest()
    state['monitoring_policy'] = {'document': raw, 'sha256': digest(policy_path), 'document_sha256': canonical, 'tach': str(tach)}
    # Changing monitoring evidence invalidates every previous load result.
    for key in tuple(state['passed']):
        if key not in ('board', 'power_cooling', 'backup', 'pci', 'driver'):
            state['passed'].pop(key)
    save_state(directory / 'state.json', state)
    return {'status': 'PASS', 'scope': 'live_monitoring_preflight', 'sample': sample,
            'hardware_control_authority': False, 'physical_certification': 'NOT_RUN'}


def command_for(stage, state, args):
    bdf = state['binding']['bdf']
    if stage == 'inference':
        from uuid import uuid4
        backend = getattr(args, 'inference_backend', 'vulkan')
        if args.model_cache is None:
            raise ControlError('cached tiny models required')
        if backend == 'hip':
            if args.hip_runtime_state is None:
                raise ControlError('state directory with a registered HIP runtime required')
            options = ['--hip-runtime-state', str(args.hip_runtime_state.absolute())]
        else:
            if args.llama_bin is None:
                raise ControlError('explicit pinned Vulkan llama binary directory required')
            options = ['--bin', str(args.llama_bin.absolute())]
        return [sys.executable, '-m', 'inference.benchmark', str(args.model_cache.absolute()), *options,
                '--backend', backend, '--pci', bdf, '--output', str(args.directory/('llama-'+uuid4().hex))]
    if stage == 'transfers':
        if args.transfer_binary is None or not args.transfer_sha256 or args.hip_index is None or not args.library_dir:
            raise ControlError('hash-bound transfer executable, isolated libraries and exact index required')
        from uuid import uuid4
        command=[sys.executable,'-m','hip.collectors','--inherit-supervision',str(args.transfer_binary),'--sha256',args.transfer_sha256,
                 '--device',str(args.hip_index),bdf,'--output',str(args.directory/('transfers-'+uuid4().hex))]
        for library in args.library_dir:command+=['--library-dir',str(library)]
        return command
    if stage == 'vram':
        if args.hip_lab is None or args.hip_index is None or args.hip_index < 0 or args.vram_build is None:
            raise ControlError('VRAM stage requires the pinned HIP lab, build directory and device index')
        return [str(PROJECT / 'hip/run-vram.sh'),str(args.hip_lab),str(args.vram_build),str(args.hip_index),bdf,str(getattr(args,'vram_coverage',90))+'%']
    if stage in DURATIONS:
        if args.hip_lab is None or args.hip_index is None or args.hip_index < 0 or args.stability_build is None:
            raise ControlError('native stability requires explicit HIP lab, build directory and device index')
        return [str(PROJECT / 'hip/run-stability.sh'), str(args.hip_lab), str(args.stability_build),
                str(args.hip_index), bdf, str(DURATIONS[stage])]
    if stage in ('hip', 'blas'):
        if args.hip_index is None or args.hip_index < 0:
            raise ControlError('explicit nonnegative HIP index required')
        if args.hip_lab is not None:
            from sdk.deploy import bundled_file
            native = bundled_file('share/vegarevive/collectors/gfx900-smoke') if stage == 'hip' else None
            if native is not None and not (args.hip_lab / 'root/usr').is_dir():
                if any(key.startswith('HSA_OVERRIDE_GFX_VERSION') for key in os.environ):
                    raise ControlError('native HIP validation requires unset architecture overrides')
                libraries = args.hip_lab.absolute() / 'lib'
                if not (libraries / 'libamdhip64.so.7').is_file():
                    raise ControlError('a staged HIP 7 runtime is required with the bundled numerical probe')
                return ['/usr/bin/env', 'LD_LIBRARY_PATH=' + str(libraries), str(native),
                        str(args.hip_index), bdf]
            return [sys.executable, '-m', 'rocm.lab', 'validate-device', str(args.hip_lab),
                    '--hip-index', str(args.hip_index), '--pci', bdf]
        if stage == 'blas':
            raise ControlError('rocBLAS/hipBLAS validation requires the pinned HIP lab')
        return [str(PROJECT / 'hip/run-smoke.sh'), str(args.hip_index), bdf]
    if stage == 'vulkan':
        from sdk.deploy import bundled_file
        binary = bundled_file('share/vegarevive/vulkan/probe')
        if binary is not None:
            shader = bundled_file('share/vegarevive/vulkan/probe.spv')
            if shader is None:
                raise ControlError('bundled Vulkan probe is missing its validated shader')
            return [str(binary), str(shader), bdf]
        return [str(PROJECT / 'kernels/run-vulkan-probe.sh'), bdf]
    if stage == 'opencl':
        return [sys.executable, '-m', 'compute.opencl_probe', '--pci', bdf]
    if stage == 'torch' and args.torch_lab is not None:
        if args.hip_index is None or args.hip_index < 0:
            raise ControlError('explicit nonnegative HIP index required')
        return [sys.executable, '-m', 'rocm.torch_lab', 'verify', str(args.torch_lab),
                '--hip-index', str(args.hip_index), '--pci', bdf]
    raise ControlError('stage requires its pinned lab; arbitrary commands are not accepted')


def numerical_result(stage, report, bdf, *, inference_backend='vulkan'):
    if report.get('status') != 'PASS' or report.get('cleanup', {}).get('status') != 'PASS' or report.get('exit_code') != 0:
        return False
    value = report.get('result')
    if not isinstance(value, dict):
        return False
    if stage == 'transfers':
        from hip.collectors import validate_result as transfer_validation
        selected=value.get('devices')
        if not isinstance(selected,list) or len(selected)!=1 or selected[0].get('bdf')!=bdf:return False
        if value.get('backend')!='HIP':return False
        rows=value.get('measurements',[])
        if not {'host_to_device','device_to_host','device_local_copy'}.issubset({r.get('operation') for r in rows if isinstance(r,dict)}):return False
        if any(not isinstance(r,dict) or r.get('bdf')!=bdf for r in rows):return False
        try:transfer_validation(value,[(selected[0]['hip_index'],bdf)])
        except (ValueError,KeyError,TypeError):return False
        return True
    if stage == 'inference':
        import json
        reference=json.loads((PROJECT/'inference/model-lock.json').read_text())
        measurements=value.get('measurements')
        return (inference_backend in ('hip', 'vulkan') and
                value.get('status')=='PASS' and value.get('scope')=='GPU_NUMERICAL_PASS' and value.get('backend')==inference_backend and
                value.get('device',{}).get('bdf')==bdf and value.get('model',{}).get('sha256')==reference['model']['sha256'] and
                value.get('hardware_certification')=='NOT_RUN' and isinstance(measurements,list) and len(measurements)>=3 and
                all(isinstance(r,dict) and r.get('tokens')==reference['expected_tokens']['F32'] for r in measurements))
    if stage == 'vram':
        allocated=value.get('allocated_bytes');free=value.get('available_bytes_at_start');iterations=value.get('iterations')
        return (value.get('status')=='PASS' and value.get('scope')=='GPU_NUMERICAL_PASS' and
                value.get('architecture')=='gfx900' and value.get('bdf')==bdf and
                type(allocated) is int and type(free) is int and 0<allocated<=free and allocated>=free*.899 and
                type(iterations) is int and iterations>=1 and value.get('patterns')==40 and value.get('mismatches')==0 and
                value.get('checked_words')==allocated//4*80*iterations and
                value.get('coverage')=='allocated_buffer_only' and value.get('full_hbm_integrity')=='NOT_TESTED')
    if stage in DURATIONS:
        return (value.get('status') == 'PASS' and value.get('scope') == 'GPU_NUMERICAL_PASS' and
                value.get('architecture') == 'gfx900' and value.get('bdf') == bdf and
                value.get('requested_seconds') == DURATIONS[stage] and
                type(value.get('observed_seconds')) in (int, float) and
                DURATIONS[stage] <= value['observed_seconds'] <= DURATIONS[stage] + 30 and
                type(value.get('verified_iterations')) is int and value['verified_iterations'] > 0 and
                type(value.get('matrix')) is int and value['matrix'] >= 16 and
                value.get('checked_outputs_per_iteration') == value['matrix'] ** 2 and value.get('cancelled') is False)
    if stage in ('hip', 'blas'):
        record = value.get('numerical_record', value)
        if (record.get('bdf') != bdf or record.get('architecture') != 'gfx900' or
                record.get('checked_elements') != 1048576 or
                value.get('status') not in ('PASS', 'NUMERICAL_PASS')):
            return False
        return stage != 'blas' or record.get('rocblas_sgemm') == record.get('hipblas_sgemm') == 'PASS'
    if stage == 'vulkan':
        return validate_result('E', {'exit_code': 0, 'result': value}, bdf)
    if stage == 'torch':
        return validate_result('D', {'exit_code': 0, 'result': value}, bdf)
    if stage == 'opencl':
        return (value.get('status') == 'PASS' and value.get('scope') == 'physical_gpu' and
                value.get('cpu_fallback') is False and value.get('checked_elements') == 64 and
                value.get('device', {}).get('pci') == bdf and value['device'].get('vendor_id') == 0x1002 and
                value['device'].get('device_type') == 4)
    return False


def run_stage(directory, state, stage, args, canceled=lambda: False):
    require(state, stage)
    if stage not in ('inference', 'transfers', 'vram', 'hip', 'vulkan', 'opencl', 'blas', 'torch', *DURATIONS):
        raise ControlError('only named correctness and progressive stability stages may execute')
    if not args.attended or os.geteuid() == 0:
        raise ControlError('an unprivileged attending operator is required for physical loads')
    device = selected_device(state)
    record = state.get('monitoring_policy')
    if not isinstance(record, dict):
        raise ControlError('board-specific monitoring preflight required')
    policy = ThermalPolicy.from_document(record['document'], state['board'], device.fingerprint())
    sampler = SysfsSampler(device, record['tach'], KernelFaultMonitor(device.path.name))
    command = command_for(stage, state, args)
    update(directory, state, stage, {'status': 'NOT_RUN', 'scope': 'attended_attempt_started',
           'recovery': 'An interrupted attempt cannot preserve its previous PASS. Inspect its evidence and driver before rerunning.'})
    started, runs, status, failure, duration = time.monotonic(), [], 'PASS', None, DURATIONS.get(stage, 0)
    while True:
        attempt = directory / f'work-{len(state["attempts"])+1:05d}-{len(runs):05d}'
        attempt.mkdir(mode=0o700)
        report = supervise(command, max(180, duration + 90), sampler, policy, attempt, canceled=canceled,
                           output_limit=4 * 1024**2 if duration else 256 * 1024)
        valid = numerical_result(stage, report, device.path.name, inference_backend=getattr(args, 'inference_backend', 'vulkan'))
        runs.append({'directory': attempt.name, 'status': report['status'], 'numerical_match': valid,
                     'telemetry_sha256': report['telemetry_sha256'], 'telemetry_file': report['telemetry_file'],
                     'stdout_sha256': report['stdout_sha256'],
                     'cleanup': report['cleanup'], 'seconds': report['seconds'], 'failure': report['failure']})
        if not valid:
            status = report['status'] if report['status'] in ('BLOCKED', 'CANCELED', 'TIMEOUT') else 'FAIL'
            failure = report.get('failure') or 'collector did not return exact device-bound numerical evidence'
            break
        break
    return update(directory, state, stage, {'status': status, 'scope': 'GPU_NUMERICAL_PASS' if status == 'PASS' else 'physical_attempt',
                  'duration_requested_s': duration, 'elapsed_s': time.monotonic() - started, 'runs': runs,
                  **({'inference_backend': getattr(args, 'inference_backend', 'vulkan')} if stage == 'inference' else {}),
                  'failure': failure, 'firmware_sha256': original(state), 'runtime_settings_changed': False,
                  'stability_scope': 'continuous native numerical load with external monitoring; production workload certification remains separate'})


def plan(state):
    return {'board': state.get('board'), 'serial': state.get('serial'),
            'stages': [{'id': key, 'prerequisites': list(deps),
                        'status': 'PASS' if key in state['passed'] else 'NOT_RUN' if all(d in state['passed'] for d in deps) else 'BLOCKED',
                        'duration_s': DURATIONS.get(key)} for key, deps in STAGES.items()],
            'stock_baseline_complete': all(key in state['passed'] for key in REQUIRED_STOCK),
            'physical_certification': 'NOT_RUN', 'runtime_write_authority': False, 'firmware_write_authority': False}


def dual_plan(a, b):
    if a['board'] == b['board'] or a['serial'] == b['serial']:
        raise ControlError('two independently identified physical boards required')
    binding_a, binding_b = a.get('binding'), b.get('binding')
    if isinstance(binding_a, dict) and isinstance(binding_b, dict) and binding_a['fingerprint'] == binding_b['fingerprint']:
        raise ControlError('both records refer to the same physical GPU')
    ready = all(key in state['passed'] for state in (a, b) for key in REQUIRED_STOCK)
    return {'status': 'NOT_RUN' if ready else 'BLOCKED', 'boards': [plan(a), plan(b)],
            'next': ['simultaneous PCI/BAR enumeration', 'per-card monitoring', 'measured transfers', 'RCCL correctness'],
            'p2p': 'NOT_RUN', 'multi_gpu_execution': 'NOT_RUN', 'unified_vram': False,
            'runtime_and_firmware_authority': False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='action', required=True)
    commands.add_parser('discover')
    init = commands.add_parser('init')
    init.add_argument('directory', type=Path)
    init.add_argument('--board', choices=BOARD_IDS, required=True)
    for name in ('serial', 'manufacturing', 'pcb-color', 'operator'):
        init.add_argument('--'+name, required=True)
    for name in ('plan', 'show', 'inspect', 'backup', 'pci', 'driver', 'monitoring', 'run'):
        sub = commands.add_parser(name)
        sub.add_argument('directory', type=Path)
        if name == 'inspect':
            for flag in ('psu-verified', 'connectors-verified', 'forced-airflow', 'attended'):
                sub.add_argument('--'+flag, action='store_true', required=True)
        elif name == 'backup':
            sub.add_argument('--archive', type=Path, required=True)
            sub.add_argument('--chip-model', required=True)
            sub.add_argument('--chip-bytes', type=int, required=True)
            for flag in ('independent-reads', 'programmer-voltage-verified', 'recovery-verified'):
                sub.add_argument('--'+flag, action='store_true', required=True)
            sub.add_argument('reads', type=Path, nargs=3)
        elif name == 'pci':
            sub.add_argument('bdf')
        elif name == 'monitoring':
            sub.add_argument('--policy', type=Path, required=True)
            sub.add_argument('--tach', type=Path, required=True)
        elif name == 'run':
            sub.add_argument('stage', choices=('inference', 'transfers', 'vram', 'hip', 'vulkan', 'opencl', 'blas', 'torch', *DURATIONS))
            sub.add_argument('--attended', action='store_true', required=True)
            sub.add_argument('--hip-index', type=int)
            sub.add_argument('--hip-lab', type=Path)
            sub.add_argument('--torch-lab', type=Path)
            sub.add_argument('--stability-build', type=Path)
            sub.add_argument('--vram-build', type=Path)
            sub.add_argument('--vram-coverage',type=int,choices=range(90,96),default=90,metavar='90..95')
            sub.add_argument('--llama-bin', type=Path); sub.add_argument('--model-cache', type=Path)
            sub.add_argument('--inference-backend', choices=('vulkan', 'hip'), default='vulkan')
            sub.add_argument('--hip-runtime-state', type=Path)
            sub.add_argument('--transfer-binary', type=Path); sub.add_argument('--transfer-sha256')
            sub.add_argument('--library-dir',type=Path,action='append')
    dual = commands.add_parser('dual-plan')
    dual.add_argument('a', type=Path); dual.add_argument('b', type=Path)
    args = parser.parse_args()
    canceled = False
    def cancel(signum, frame):
        nonlocal canceled
        canceled = True
    for signum in (signal.SIGINT, signal.SIGTERM):
        signal.signal(signum, cancel)
    try:
        if args.action == 'discover':
            result = {'host': host_identity(), 'devices': inventory()['devices'], 'physical_certification': 'NOT_RUN'}
        elif args.action == 'init':
            result = create(args.directory, args.board, args.serial, args.manufacturing, args.pcb_color, args.operator)
        elif args.action == 'dual-plan':
            result = dual_plan(load(args.a), load(args.b))
        else:
            directory = private_directory(args.directory)
            with lock(directory / '.lock'):
                state = load(directory)
                if args.action in ('plan', 'show'):
                    result = plan(state) if args.action == 'plan' else state
                elif args.action == 'inspect':
                    result = cooling_intake(directory, state, args)
                elif args.action == 'backup':
                    result = backup_intake(directory, state, args)
                elif args.action == 'pci':
                    result = bind_inventory(directory, state, args.bdf)
                elif args.action == 'driver':
                    result = driver_intake(directory, state)
                elif args.action == 'monitoring':
                    result = monitoring_intake(directory, state, args.policy, args.tach)
                else:
                    result = run_stage(directory, state, args.stage, args, canceled=lambda: canceled)
        print(json.dumps(result, indent=2, allow_nan=False))
        return 1 if result.get('status') in ('FAIL', 'TIMEOUT', 'CANCELED') else 2 if result.get('status') == 'BLOCKED' else 0
    except (OSError, KeyError, TypeError, ValueError, ControlError) as exc:
        parser.exit(2, f'Stock qualification: {exc}\n')


if __name__ == '__main__':
    raise SystemExit(main())
