"""Digest-bound, timeout-limited launcher for attended HIP/RCCL collectors."""
import argparse
from hashlib import file_digest
import json
import math
import os
from pathlib import Path
import re
import signal
import subprocess
from time import monotonic, sleep
from statistics import median

from compute.opencl_probe import BDF


def validate_result(report, selected):
    if not isinstance(report, dict) or report.get('status') != 'PASS':
        raise ValueError('collector did not return PASS')
    expected = [{'hip_index': index, 'bdf': bdf} for index, bdf in selected]
    if report.get('devices') != expected or report.get('architecture') != 'gfx900':
        raise ValueError('collector architecture or device selection differs')
    if report.get('scope') != ('multi_gpu_execution' if len(selected)>1 else 'physical_gpu_execution'):
        raise ValueError('collector scope differs from selected device count')
    if report.get('hardware_certification') != 'NOT_RUN':
        raise ValueError('collector must not claim hardware certification')
    rows = report.get('measurements')
    if not isinstance(rows, list) or not rows:
        raise ValueError('missing measured outputs')
    for row in rows:
        if (not isinstance(row, dict) or row.get('status') != 'PASS' or row.get('correctness') != 'PASS'
                or type(row.get('payload_bytes_per_trial')) is not int or row['payload_bytes_per_trial'] <= 0
                or not isinstance(row.get('seconds'), list) or len(row['seconds'])<3
                or any(type(v) not in (int,float) or not math.isfinite(v) or v<=0 for v in row['seconds'])):
            raise ValueError('invalid timing or numerical evidence')
        midpoint = median(row['seconds'])
        if (type(row.get('median_seconds')) not in (int,float) or not math.isclose(row['median_seconds'],midpoint,rel_tol=1e-9)
                or type(row.get('payload_GB_per_s')) not in (int,float)
                or not math.isclose(row['payload_GB_per_s'],row['payload_bytes_per_trial']/midpoint/1e9,rel_tol=1e-9)):
            raise ValueError('reported bandwidth or median differs from measured inputs')
    return report


def launch(binary, expected_sha256, library_dirs, selected, size, repeats, output, timeout=120, *, inherit_supervision=False):
    if type(inherit_supervision) is not bool:raise ValueError('explicit supervision mode required')
    if os.environ.get('HSA_OVERRIDE_GFX_VERSION') is not None:
        raise ValueError('architecture override must be unset')
    if (not isinstance(selected,list) or not 1<=len(selected)<=4
            or any(type(index) is not int or not 0<=index<256 or not BDF.fullmatch(bdf) for index,bdf in selected)
            or len({index for index,bdf in selected})!=len(selected) or len({bdf for index,bdf in selected})!=len(selected)):
        raise ValueError('one to four unambiguous index and BDF pairs required')
    if type(size) is not int or not 4096<=size<=64*1024**2 or size%4 or type(repeats) is not int or not 3<=repeats<=50:
        raise ValueError('bounded transfer bytes and repeats required')
    if type(timeout) is not int or not 1<=timeout<=300:
        raise ValueError('bounded timeout required')
    if binary.is_symlink() or not binary.is_file() or not binary.stat().st_size<=64*1024**2:
        raise ValueError('bounded regular collector executable required')
    with binary.open('rb') as handle:
        actual=file_digest(handle,'sha256').hexdigest()
    if not re.fullmatch('[a-f0-9]{64}',expected_sha256) or actual!=expected_sha256:
        raise ValueError('collector executable digest differs')
    for directory in library_dirs:
        if not directory.is_absolute() or not directory.is_dir():
            raise ValueError('explicit existing absolute runtime library directories required')
    command=[str(binary.resolve())]
    for index,bdf in selected:command.extend(['--device',str(index),bdf])
    command.extend(['--bytes',str(size),'--repeats',str(repeats)])
    if not os.access('/dev/kfd',os.R_OK|os.W_OK):
        return {'status':'BLOCKED','scope':'device_access_gate','reason':'read/write /dev/kfd access required',
                'hardware_certification':'NOT_RUN','selected_devices':selected,'binary_sha256':actual}
    from control.access import inspect_device
    for _,bdf in selected:
        access=inspect_device(bdf)
        if access['status']!='ACCESSIBLE' or access['kfd']['status']!='PASS':
            return {'status':'BLOCKED','scope':'device_access_gate','reason':f'independent DRM/KFD access failed for {bdf}',
                    'hardware_certification':'NOT_RUN','selected_devices':selected,'binary_sha256':actual}
    output.mkdir(parents=False,exist_ok=False)
    environment={'PATH':'/usr/bin:/bin','LD_LIBRARY_PATH':':'.join(str(d) for d in library_dirs),
                 'LC_ALL':'C','OMP_NUM_THREADS':'1','NCCL_DEBUG':'INFO','NCCL_DEBUG_SUBSYS':'INIT,GRAPH,P2P,COLL',
                 'HOME':str(output.resolve()),'TMPDIR':str(output.resolve())}
    request={'command':command,'environment':environment,'binary_sha256':actual,'timeout_seconds':timeout,
             'hardware_certification':'NOT_RUN'}
    (output/'request.json').write_text(json.dumps(request,indent=2)+'\n')
    with (output/'stdout.json').open('xb') as stdout,(output/'runtime.log').open('xb') as stderr:
        limited=['/usr/bin/prlimit','--fsize=8388608:8388608',f'--cpu={timeout+5}:{timeout+5}','--',*command]
        process=subprocess.Popen(limited,stdout=stdout,stderr=stderr,env=environment,start_new_session=not inherit_supervision)
        started=monotonic();failure=None
        try:
            while process.poll() is None:
                if monotonic()-started>timeout:
                    failure='collector timeout';break
                if stdout.tell()>8*1024**2 or stderr.tell()>8*1024**2:
                    failure='collector output limit exceeded';break
                sleep(.05)
        finally:
            if process.poll() is None:
                if inherit_supervision:process.terminate()
                else:os.killpg(process.pid,signal.SIGTERM)
                try:process.wait(timeout=3)
                except subprocess.TimeoutExpired:
                    if inherit_supervision:process.kill()
                    else:os.killpg(process.pid,signal.SIGKILL)
                    process.wait(timeout=3)
    if failure or process.returncode:
        report={'status':'FAIL','reason':failure or f'collector exited {process.returncode}',
                'hardware_certification':'NOT_RUN','cleanup':'owned process group terminated or exited; driver state requires inspection'}
    else:
        try:
            report=validate_result(json.loads((output/'stdout.json').read_text()),selected)
        except (ValueError,TypeError,KeyError) as exc:
            report={'status':'FAIL','reason':f'collector output rejected: {exc}',
                    'hardware_certification':'NOT_RUN','cleanup':'owned process exited; no valid numerical evidence'}
    (output/'result.json').write_text(json.dumps(report,indent=2,allow_nan=False)+'\n')
    return report


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--inherit-supervision',action='store_true',help=argparse.SUPPRESS)
    p.add_argument('binary',type=Path);p.add_argument('--sha256',required=True)
    p.add_argument('--library-dir',type=Path,action='append',required=True)
    p.add_argument('--device',action='append',nargs=2,metavar=('HIP_INDEX','PCI_BDF'),required=True)
    p.add_argument('--bytes',type=int,default=4*1024**2);p.add_argument('--repeats',type=int,default=5)
    p.add_argument('--timeout',type=int,default=120);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args()
    try:
        report=launch(a.binary,a.sha256,a.library_dir,[(int(i),bdf) for i,bdf in a.device],a.bytes,a.repeats,a.output,a.timeout,inherit_supervision=a.inherit_supervision)
        print(json.dumps(report,indent=2,allow_nan=False))
        if report['status']!='PASS':raise SystemExit(2 if report['status']=='BLOCKED' else 1)
    except (OSError,ValueError,TypeError,subprocess.SubprocessError) as exc:
        p.exit(2,f'Collector: {exc}\n')


if __name__=='__main__':main()
