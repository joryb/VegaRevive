"""Pinned ONNX FP32 Add qualification with explicit CPU or DXGI-bound DirectML."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from time import perf_counter

from control.stability import finite
from .report import validate

LOCK = Path(__file__).with_name('onnx-lock.json')


def select_adapter(inventory, luid):
    validate(inventory, 'inventory')
    matches = [row for row in inventory['adapters'] if row['luid'] == luid]
    if len(matches) != 1:
        raise ValueError('Exactly one live DXGI adapter must match the requested LUID')
    adapter = matches[0]
    if (adapter['software_adapter'] or adapter['vendor_id'] != 0x1002 or adapter['device_id'] not in (0x6860,0x6861)
            or type(adapter.get('ort_adapter_index')) is not int or not 0 <= adapter['ort_adapter_index'] < 64):
        raise ValueError('Hardware AMD identity and exact legacy DXGI ordinal are required')
    return adapter


def profile_provider(events, expected):
    if not isinstance(events, list) or len(events) > 10000:
        raise ValueError('Invalid ONNX profiling event inventory')
    rows = []
    for event in events:
        if not isinstance(event, dict):
            raise ValueError('Malformed profiling event')
        if event.get('cat') != 'Node':
            continue
        arguments = event.get('args', {})
        if not isinstance(arguments, dict):
            raise ValueError('Malformed profiling arguments')
        provider = arguments.get('provider')
        if provider is None:
            if 'kernel_time' in event.get('name', ''):
                raise ValueError('Kernel execution provider is unavailable')
            continue
        if provider != expected:
            raise ValueError('CPU or unexpected execution provider fallback detected')
        if not finite(event.get('dur')) or event['dur'] < 0:
            raise ValueError('Invalid profiling duration')
        rows.append({'provider':provider, 'name':event.get('name'), 'duration_us':event['dur'],
                     'operation':arguments.get('op_name')})
    if not rows:
        raise ValueError('No operator execution provider evidence was recorded')
    return rows


def inventory(executable, expected_sha):
    if not expected_sha or not re.fullmatch(r'[a-f0-9]{64}', expected_sha):
        raise ValueError('Expected native collector digest is required')
    if executable.is_symlink() or not executable.is_file():
        raise ValueError('Regular native collector required')
    if sha256(executable.read_bytes()).hexdigest() != expected_sha:
        raise ValueError('Native collector digest differs')
    process = subprocess.run([str(executable.resolve()),'inventory'],capture_output=True,timeout=15,check=False)
    if process.returncode or len(process.stdout) > 65536:
        raise ValueError('Live DXGI inventory failed')
    result=json.loads(process.stdout)
    validate(result,'inventory')
    return result


def execute(args):
    import numpy as np
    import onnx
    import onnxruntime as ort
    versions={'numpy':np.__version__, 'onnx':onnx.__version__, 'onnxruntime-directml':ort.__version__}
    lock=json.loads(LOCK.read_text())
    expected={row['name']:row['version'] for row in lock['packages']}
    if any(version != expected[name] for name,version in versions.items()):
        raise ValueError('Pinned ONNX environment versions differ')
    for module in (np,onnx,ort):
        if not Path(module.__file__).resolve().is_relative_to(Path(sys.prefix).resolve()):
            raise ValueError('Dependency is outside the isolated environment')
    if args.output.exists():
        raise ValueError('Choose a new evidence directory')
    args.output.mkdir(parents=True)
    original=None
    if not args.cpu_reference:
        if os.name != 'nt' or args.dxgi_binary is None:
            raise ValueError('Windows and a digest-bound live DXGI collector are required')
        original=select_adapter(inventory(args.dxgi_binary,args.binary_sha256),args.luid)
        if 'DmlExecutionProvider' not in ort.get_available_providers():
            raise ValueError('DirectML execution provider is unavailable')
    model=onnx.helper.make_model(onnx.helper.make_graph(
        [onnx.helper.make_node('Add',['a','b'],['y'])], 'VegaRevive-FP32-Add',
        [onnx.helper.make_tensor_value_info('a',onnx.TensorProto.FLOAT,[64]),
         onnx.helper.make_tensor_value_info('b',onnx.TensorProto.FLOAT,[64])],
        [onnx.helper.make_tensor_value_info('y',onnx.TensorProto.FLOAT,[64])]),
        producer_name='VegaRevive',opset_imports=[onnx.helper.make_opsetid('',13)],ir_version=8)
    onnx.checker.check_model(model)
    data=model.SerializeToString()
    (args.output/'fixed-add.onnx').write_bytes(data)
    options=ort.SessionOptions()
    options.execution_mode=ort.ExecutionMode.ORT_SEQUENTIAL
    options.enable_mem_pattern=False
    options.enable_profiling=True
    options.profile_file_prefix=str((args.output/'ort-profile').resolve())
    options.log_severity_level=3
    provider='CPUExecutionProvider' if args.cpu_reference else 'DmlExecutionProvider'
    if not args.cpu_reference:
        options.add_session_config_entry('session.disable_cpu_ep_fallback','1')
    providers=[provider] if args.cpu_reference else [(provider,{'device_id':str(original['ort_adapter_index'])})]
    session=ort.InferenceSession(data,sess_options=options,providers=providers)
    if provider not in session.get_providers():
        raise ValueError('Requested execution provider was not admitted')
    first=np.arange(64,dtype=np.float32)+1
    second=np.arange(64,dtype=np.float32)
    expected_output=first+second
    timings=[]
    for repeat in range(4):
        started=perf_counter()
        values=session.run(['y'],{'a':first,'b':second})[0]
        elapsed=(perf_counter()-started)*1000
        if (values.dtype != np.float32 or values.shape != (64,) or not np.array_equal(values,expected_output)
                or not finite(elapsed) or elapsed <= 0):
            raise ValueError('ONNX numerical output or timing mismatch')
        if repeat:
            timings.append(elapsed)
    profile=Path(session.end_profiling()).resolve()
    if not profile.is_relative_to(args.output.resolve()) or profile.stat().st_size > 4*1024**2:
        raise ValueError('Profiling evidence escaped the output directory or size bound')
    trace=profile.read_bytes()
    nodes=profile_provider(json.loads(trace),provider)
    if original is not None:
        current=select_adapter(inventory(args.dxgi_binary,args.binary_sha256),args.luid)
        keys=('luid','vendor_id','device_id','subsystem_id','revision','software_adapter','ort_adapter_index')
        if any(current[key] != original[key] for key in keys):
            raise ValueError('DXGI device identity or ordinal changed during inference')
    result={'schema':1,'status':'PASS','backend':'onnxruntime-'+provider,'scope':'cpu_reference' if args.cpu_reference else 'physical_gpu',
            'evidence_class':'CPU_NUMERICAL_PASS' if args.cpu_reference else 'GPU_NUMERICAL_PASS',
            'hardware_certification':'NOT_RUN','cpu_fallback':args.cpu_reference,'versions':versions,
            'checked_elements_per_call':64,'warmup_calls':1,'repeated_ms':timings,
            'timing_scope':'host_session_run_including_copy_and_sync','model_sha256':sha256(data).hexdigest(),
            'profile_sha256':sha256(trace).hexdigest(),'executed_nodes':nodes,'adapter':original,
            'native_collector_sha256':args.binary_sha256 if original is not None else None}
    (args.output/'result.json').write_text(json.dumps(result,indent=2)+'\n')
    return result


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    selection=parser.add_mutually_exclusive_group(required=True)
    selection.add_argument('--luid')
    selection.add_argument('--cpu-reference',action='store_true')
    parser.add_argument('--dxgi-binary',type=Path)
    parser.add_argument('--binary-sha256')
    parser.add_argument('--output',required=True,type=Path)
    parser.add_argument('--worker',action='store_true',help=argparse.SUPPRESS)
    args=parser.parse_args()
    if not args.worker:
        try:
            process=subprocess.run([sys.executable,'-m','windows.compute.onnx_add',*sys.argv[1:],'--worker'],
                                   capture_output=True,timeout=90,check=False)
            sys.stdout.buffer.write(process.stdout)
            sys.stderr.buffer.write(process.stderr)
            raise SystemExit(process.returncode)
        except subprocess.TimeoutExpired:
            print(json.dumps({'status':'FAIL','reason':'ONNX execution timeout; child terminated','hardware_certification':'NOT_RUN'}))
            raise SystemExit(1)
    try:
        print(json.dumps(execute(args),indent=2))
    except (OSError,ValueError,RuntimeError,ImportError) as exc:
        print(json.dumps({'status':'BLOCKED' if isinstance(exc,(OSError,ImportError)) else 'FAIL',
                          'reason':str(exc),'hardware_certification':'NOT_RUN'}))
        raise SystemExit(2)


if __name__=='__main__':
    main()
