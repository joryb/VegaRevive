"""Read-only runtime inventory and explicit selection; discovery is not qualification."""
import argparse
import ctypes.util
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import platform
import re
import shutil
import subprocess
import sys

from control.sysfs import inventory, number

RUNTIMES = ('hip', 'vulkan', 'opencl', 'directml', 'cpu')
LIBRARIES = {'hip': 'amdhip64', 'vulkan': 'vulkan', 'opencl': 'OpenCL', 'directml': 'DirectML'}
BDF = re.compile(r'[0-9a-f]{4}:[0-9a-f]{2}:[01][0-9a-f]\.[0-7]')


def matrix(observation, libraries, *, system=None, kfd=False, render=False, scope='live_read_only', accessibility=None):
    system = system or platform.system()
    if not isinstance(observation, dict) or not isinstance(observation.get('devices'), list):
        raise ValueError('device inventory required')
    from control.access import accessible, matches
    rows = []; seen = set()
    fingerprints = [g.get('fingerprint') for g in observation['devices'] if g.get('fingerprint')]
    duplicates = {f for f in fingerprints if fingerprints.count(f)>1}
    for gpu in observation['devices']:
        identity = gpu['identity']; bdf = identity['bdf']
        if not BDF.fullmatch(bdf) or bdf in seen:
            raise ValueError('canonical unique PCI addresses required')
        seen.add(bdf)
        target = identity.get('vendor') == '0x1002' and identity.get('device') in ('0x6860', '0x6861')
        metrics = gpu.get('telemetry', {}); total = number(metrics.get('mem_info_vram_total')); used = number(metrics.get('mem_info_vram_used'))
        total = total if total is not None and total > 0 else None
        free = total-used if total is not None and used is not None and 0 <= used <= total else None
        observed = (accessibility or {}).get(bdf,gpu.get('access',{}))
        checked = {**gpu,'access':observed}
        render_access = accessible(checked)
        hip_access = accessible(checked,hip=True)
        duplicate = gpu.get('fingerprint') in duplicates
        state = 'UNSUPPORTED' if not target else 'FAILED' if duplicate or (observed and not matches(gpu,observed)) else 'ACCESSIBLE' if render_access else 'BLOCKED' if observed else 'DETECTED'
        runtime_rows = []
        for name in RUNTIMES[:-1]:
            reasons = []
            if duplicate: reasons.append('duplicate physical device identity')
            if not target: reasons.append('device is outside the admitted Vega10 PCI identity set')
            if not libraries.get(name): reasons.append('runtime library not discovered')
            if name == 'hip':
                if system != 'Linux': reasons.append('native gfx900 Windows HIP is not established')
                if identity.get('driver') != 'amdgpu': reasons.append('AMDGPU driver not bound')
                if not hip_access: reasons.append('KFD or render-node access unavailable')
            if name == 'directml' and system != 'Windows': reasons.append('DirectML requires Windows')
            if name in ('vulkan', 'opencl') and system == 'Linux' and not render_access:
                reasons.append('render-node access unavailable')
            runtime_rows.append({'runtime': name, 'status': 'BLOCKED' if reasons else 'IMPLEMENTED_UNVERIFIED',
                                 'library': libraries.get(name), 'reasons': reasons,
                                 'execution': 'NOT_RUN', 'production_eligible': False,
                                 'kernel_architecture_coverage': 'NOT_VERIFIED',
                                 'precision_candidates': ['float32', 'float16'] if name == 'hip' else ['float32'],
                                 'support_kind': 'native_candidate', 'runtime_version': None})
        rows.append({'bdf': bdf, 'fingerprint': gpu.get('fingerprint'), 'identity': identity,
                     'architecture': 'gfx900' if target else None,
                     'architecture_evidence': 'PCI_ID_INFERENCE' if target else 'UNKNOWN',
                     'runtime_architecture_confirmation': 'NOT_RUN', 'vram_total_bytes': total,
                     'vram_free_bytes': free, 'runtimes': runtime_rows,
                     'topology': {key: metrics.get(key) for key in ('numa_node', 'current_link_width', 'current_link_speed')},
                     'device_state': state, 'access': observed, 'compute_validation': 'NOT_RUN',
                     'health': 'DRIVER_BOUND' if identity.get('driver') else 'DRIVER_UNAVAILABLE'})
    return {'schema': 1, 'scope': scope, 'os': system, 'kernel': platform.release(),
            'devices': rows, 'cpu': {'runtime': 'cpu', 'status': 'VERIFIED', 'production_eligible': True,
                                    'scope': 'Python reference execution only; no GPU acceleration', 'precision': ['float32']},
            'aggregate_vram_bytes': sum(row['vram_total_bytes'] or 0 for row in rows),
            'aggregate_vram_complete': all(row['vram_total_bytes'] is not None for row in rows),
            'device_states':['DETECTED','ACCESSIBLE','RUNTIME_COMPATIBLE','COMPUTE_VALIDATED','BLOCKED','FAILED','UNSUPPORTED'],
            'unified_vram': False, 'hardware_certification': 'NOT_RUN',
            'observed_at': datetime.now(timezone.utc).isoformat()}


def discover():
    libraries = {}
    for name, library in LIBRARIES.items():
        if os.name == 'nt':
            candidate = Path(os.environ.get('SystemRoot', r'C:\Windows'))/'System32'/('vulkan-1.dll' if name == 'vulkan' else library+'.dll')
            libraries[name] = str(candidate) if candidate.is_file() else None
        else:
            libraries[name] = ctypes.util.find_library(library)
    report=matrix(inventory(), libraries)
    report['python_version']=platform.python_version()
    try:report['amdgpu_module_version']=Path('/sys/module/amdgpu/version').read_text().strip()[:256]
    except OSError:report['amdgpu_module_version']=None
    report['package_versions']={}
    if platform.system()=='Linux' and shutil.which('dpkg-query'):
        try:
            result=subprocess.run(['dpkg-query','-W','-f=${Package} ${Version}\\n','libvulkan1','ocl-icd-libopencl1','libamdhip64-5','libhsa-runtime64-1'],capture_output=True,timeout=2)
            if len(result.stdout)<=8192:
                report['package_versions']=dict(line.split(' ',1) for line in result.stdout.decode().splitlines() if ' ' in line)
        except (OSError,subprocess.SubprocessError,UnicodeError):pass
    report['version_evidence']='Package versions are observations; API versions and isolated runtime coverage require their native collectors.'
    return report


def select(report, requested='auto', *, bdf=None, luid=None, allow_cpu=False, experimental=False, exclude=()):
    if requested not in ('auto', *RUNTIMES) or type(allow_cpu) is not bool or type(experimental) is not bool:
        raise ValueError('explicit supported runtime and boolean policy required')
    if any(key.startswith('HSA_OVERRIDE_GFX_VERSION') for key in os.environ):
        raise ValueError('architecture spoofing is prohibited')
    if luid is not None and (bdf is not None or not isinstance(luid,str) or not re.fullmatch(r'[0-9a-f]{8}:[0-9a-f]{8}',luid)):
        raise ValueError('one exact DXGI LUID or PCI address is required')
    if bdf is not None and (not isinstance(bdf, str) or not BDF.fullmatch(bdf)):
        raise ValueError('canonical PCI selection required')
    if any(not isinstance(item, str) or not BDF.fullmatch(item) for item in exclude):
        raise ValueError('canonical PCI exclusions required')
    all_devices = report['devices']
    selected = [d for d in all_devices if d['bdf'] == bdf] if bdf else [d for d in all_devices if d.get('luid')==luid] if luid else all_devices
    if (bdf or luid) and len(selected) != 1: raise ValueError('requested device is absent or ambiguous')
    selected = [d for d in selected if d['bdf'] not in exclude]
    if bdf and not selected: raise ValueError('requested device is excluded')
    choices = []
    if requested != 'cpu':
        for device in selected:
            for candidate in device['runtimes']:
                if requested not in ('auto', candidate['runtime']): continue
                # JSON observations never confer production hardware admission.
                if experimental and report.get('scope') == 'live_read_only' and candidate['status'] == 'IMPLEMENTED_UNVERIFIED':
                    choices.append((RUNTIMES.index(candidate['runtime']), device['bdf'] or 'dxgi:'+device['luid'], candidate))
    if choices:
        _, address, candidate = min(choices)
        return {'status': 'IMPLEMENTED_UNVERIFIED', 'runtime': candidate['runtime'], 'bdf': None if address.startswith('dxgi:') else address, 'luid':address[5:] if address.startswith('dxgi:') else None,
                'experimental': True, 'cpu_fallback': False, 'execution': 'NOT_RUN', 'hardware_certification': 'NOT_RUN'}
    if allow_cpu and requested in ('auto', 'cpu') and bdf is None and luid is None:
        return {'status': 'VERIFIED', 'runtime': 'cpu', 'bdf': None, 'cpu_fallback': True,
                'reason': 'explicitly authorized CPU reference path', 'execution': 'NOT_RUN', 'hardware_certification': 'NOT_RUN'}
    return {'status': 'BLOCKED', 'runtime': None,
            'reason': 'No qualified GPU runtime is admitted; experimental selection and CPU reference require explicit opt-in.',
            'hardware_certification': 'NOT_RUN'}


def windows_matrix(observation,libraries,*,scope='imported_observation'):
    from windows.compute.report import validate
    validate(observation,'inventory')
    if observation.get('status')!='PASS':raise ValueError('failed DXGI inventory cannot enter runtime selection')
    report=matrix({'devices':[]},libraries,system='Windows',scope=scope)
    for adapter in observation['adapters']:
        target=not adapter['software_adapter'] and adapter['vendor_id']==0x1002 and adapter['device_id'] in (0x6860,0x6861)
        budget=adapter['local_memory']
        free=max(0,budget['budget_bytes']-budget['current_usage_bytes']) if budget else None
        report['devices'].append({'bdf':None,'luid':adapter['luid'],'fingerprint':None,'identity':adapter,
            'architecture':'gfx900' if target else None,'architecture_evidence':'PCI_ID_INFERENCE' if target else 'UNKNOWN',
            'vram_total_bytes':adapter['dedicated_vram_bytes'],'vram_free_bytes':free,
            'runtimes':[{'runtime':name,'status':'IMPLEMENTED_UNVERIFIED' if target and name=='directml' and libraries.get(name) else 'BLOCKED',
                        'library':libraries.get(name),'production_eligible':False,'execution':'NOT_RUN',
                        'reason':'Exact LUID DirectML collector available; other API mappings require independent discovery.'} for name in RUNTIMES[:-1]]})
    report['aggregate_vram_bytes']=sum(d['vram_total_bytes'] for d in report['devices'])
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('discover', 'select'), nargs='?', default='discover')
    parser.add_argument('--runtime', choices=('auto', *RUNTIMES), default='auto')
    parser.add_argument('--luid'); parser.add_argument('--dxgi-binary',type=Path); parser.add_argument('--binary-sha256')
    parser.add_argument('--pci'); parser.add_argument('--exclude', action='append', default=[])
    parser.add_argument('--allow-cpu', action='store_true'); parser.add_argument('--experimental', action='store_true')
    args = parser.parse_args()
    try:
        if args.dxgi_binary:
            from windows.compute.onnx_add import inventory as dxgi
            report = windows_matrix(dxgi(args.dxgi_binary,args.binary_sha256),{'directml':'native collector configured'},scope='live_read_only')
        else:report = discover()
        print(json.dumps(report if args.action == 'discover' else select(report, args.runtime, bdf=args.pci,luid=args.luid,
                         allow_cpu=args.allow_cpu, experimental=args.experimental, exclude=args.exclude), indent=2, allow_nan=False))
    except (ValueError, KeyError, OSError) as exc: parser.exit(2, f'Runtime discovery: {exc}\n')

if __name__ == '__main__': main()
