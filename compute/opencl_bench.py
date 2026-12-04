"""Bounded, explicit-device OpenCL numerical and transfer timing collector.

Device timestamps and host elapsed times are reported separately. Host
allocation with CL_MEM_ALLOC_HOST_PTR does not prove physical page pinning.
"""
import argparse
import ctypes as C
from hashlib import sha256
import json
import math
from statistics import median
import subprocess
import sys
from time import perf_counter

from .opencl_probe import BDF, I, KERNEL, P, Q, S, U, Unavailable, check, devices, library, select

MAX_BYTES = 32 * 1024**2
OPERATIONS = ('host_to_device', 'device_to_host', 'device_local_copy', 'fixed_fp32_kernel',
              'host_allocated_to_device')


def bounds(size, repeats):
    if type(size) is not int or not 4096 <= size <= MAX_BYTES or size % 4:
        raise ValueError('four-byte-aligned allocation from 4096 to 33554432 bytes required')
    if type(repeats) is not int or not 3 <= repeats <= 50:
        raise ValueError('three to fifty repeats required')


def sample_report(operation, size, samples):
    if operation not in OPERATIONS or not isinstance(samples, list) or len(samples) < 3:
        raise ValueError('known operation and repeated samples required')
    for row in samples:
        if (not isinstance(row, dict) or row.get('correct') is not True
                or any(type(row.get(key)) not in (int, float) or not math.isfinite(row[key]) or row[key] <= 0
                       for key in ('host_seconds', 'device_seconds'))):
            raise ValueError('invalid or incorrect OpenCL measurements')
    host = median(row['host_seconds'] for row in samples)
    device = median(row['device_seconds'] for row in samples)
    return {'operation': operation, 'status': 'PASS', 'payload_bytes_per_trial': size,
            'samples': samples, 'median_host_seconds': host, 'median_device_seconds': device,
            'host_payload_GB_per_s': size/host/1e9, 'device_payload_GB_per_s': size/device/1e9,
            'traffic_convention': 'one payload; device-local copy additionally writes a destination payload'}


def extensions(lib):
    signatures = {
        'clEnqueueWriteBuffer': (I, [P, P, U, S, S, P, U, P, P]),
        'clEnqueueCopyBuffer': (I, [P, P, P, S, S, S, U, P, P]),
        'clEnqueueMapBuffer': (P, [P, P, U, Q, S, S, U, P, P, P]),
        'clEnqueueUnmapMemObject': (I, [P, P, P, U, P, P]),
        'clGetEventProfilingInfo': (I, [P, U, S, P, P]),
        'clReleaseEvent': (I, [P]),
    }
    for name, (restype, argtypes) in signatures.items():
        method = getattr(lib, name)
        method.restype, method.argtypes = restype, argtypes


def benchmark(pci=None, cpu=False, size=1024**2, repeats=5):
    bounds(size, repeats)
    lib = library()
    extensions(lib)
    handle, identity = select(devices(lib), pci, cpu)
    if size * 3 > identity['vram_bytes'] // 2:
        raise Unavailable('three buffers exceed half the reported OpenCL global memory')
    owned = []
    status = I()
    def own(kind, value):
        check(status.value)
        if not value:
            raise ValueError('OpenCL returned a null benchmark resource')
        owned.append((getattr(lib, 'clRelease'+kind), value))
        return value
    mapped = None
    queue = host_buffer = None
    try:
        handles = (P*1)(handle)
        context = own('Context', lib.clCreateContext(None, 1, handles, None, None, C.byref(status)))
        queue = own('CommandQueue', lib.clCreateCommandQueue(context, handle, 2, C.byref(status)))
        a = own('MemObject', lib.clCreateBuffer(context, 1, size, None, C.byref(status)))
        b = own('MemObject', lib.clCreateBuffer(context, 1, size, None, C.byref(status)))
        host_buffer = own('MemObject', lib.clCreateBuffer(context, 1 | 16, size, None, C.byref(status)))
        mapped = lib.clEnqueueMapBuffer(queue, host_buffer, 1, 3, 0, size, 0, None, None, C.byref(status))
        check(status.value)
        if not mapped:
            raise ValueError('OpenCL returned a null mapped host allocation')
        count = size//4
        expected = (C.c_float*count)(*(float((i*13+7)%251) for i in range(count)))
        output = (C.c_float*count)()
        C.memmove(mapped, expected, size)
        expected_bytes = bytes(expected)
        check(lib.clEnqueueWriteBuffer(queue, a, 1, 0, size, expected, 0, None, None))
        source = (C.c_char_p*1)(KERNEL)
        program = own('Program', lib.clCreateProgramWithSource(context, 1, source, None, C.byref(status)))
        code = lib.clBuildProgram(program, 1, handles, b'-cl-std=CL1.2', None, None)
        if code:
            raise ValueError(f'OpenCL benchmark kernel build failed ({code})')
        kernel = own('Kernel', lib.clCreateKernel(program, b'probe', C.byref(status)))
        arg = P(b)
        check(lib.clSetKernelArg(kernel, 0, C.sizeof(arg), C.byref(arg)))
        width = S(count)
        rows = []
        for operation in OPERATIONS:
            samples = []
            for trial in range(repeats+1):
                # Poison targets before each timed operation so ignored writes fail.
                C.memset(output, 0xcd, size)
                if operation in ('host_to_device', 'host_allocated_to_device'):
                    check(lib.clEnqueueWriteBuffer(queue, a, 1, 0, size, output, 0, None, None))
                elif operation in ('device_local_copy', 'fixed_fp32_kernel'):
                    check(lib.clEnqueueWriteBuffer(queue, b, 1, 0, size, output, 0, None, None))
                check(lib.clFinish(queue))
                event = P()
                start = perf_counter()
                try:
                    if operation == 'host_to_device':
                        check(lib.clEnqueueWriteBuffer(queue, a, 0, 0, size, expected, 0, None, C.byref(event)))
                    elif operation == 'host_allocated_to_device':
                        check(lib.clEnqueueWriteBuffer(queue, a, 0, 0, size, mapped, 0, None, C.byref(event)))
                    elif operation == 'device_to_host':
                        check(lib.clEnqueueReadBuffer(queue, a, 0, 0, size, output, 0, None, C.byref(event)))
                    elif operation == 'device_local_copy':
                        check(lib.clEnqueueCopyBuffer(queue, a, b, 0, 0, size, 0, None, C.byref(event)))
                    else:
                        check(lib.clEnqueueNDRangeKernel(queue, kernel, 1, None, C.byref(width), None, 0, None, C.byref(event)))
                    check(lib.clFinish(queue))
                    elapsed = perf_counter()-start
                    if not event.value:
                        raise ValueError('OpenCL event missing')
                    begin, end = Q(), Q()
                    check(lib.clGetEventProfilingInfo(event, 0x1282, C.sizeof(begin), C.byref(begin), None))
                    check(lib.clGetEventProfilingInfo(event, 0x1283, C.sizeof(end), C.byref(end), None))
                    if end.value <= begin.value:
                        raise ValueError('OpenCL profiling timestamps did not advance')
                    duration = (end.value-begin.value)/1e9
                    if operation != 'device_to_host':
                        memory = b if operation in ('device_local_copy', 'fixed_fp32_kernel') else a
                        check(lib.clEnqueueReadBuffer(queue, memory, 1, 0, size, output, 0, None, None))
                    if operation == 'fixed_fp32_kernel':
                        correct = all(output[i] == float(i*2+1) for i in range(count))
                    else:
                        correct = bytes(output) == expected_bytes
                    if not correct:
                        raise ValueError(f'OpenCL {operation} numerical mismatch')
                    if trial:
                        samples.append({'host_seconds': elapsed, 'device_seconds': duration, 'correct': True})
                finally:
                    if event.value:
                        check(lib.clReleaseEvent(event))
            rows.append(sample_report(operation, size, samples))
        return {'schema': 1, 'status': 'PASS', 'backend': 'OpenCL', 'device': identity,
                'scope': 'CPU_FIXTURE_EXECUTION' if cpu else 'GPU_BENCHMARK_PASS',
                'cpu_fallback': cpu, 'hardware_certification': 'NOT_RUN', 'kernel_sha256': sha256(KERNEL).hexdigest(),
                'measurements': rows, 'warmup_trials_excluded_per_operation': 1,
                'host_allocation': 'CL_MEM_ALLOC_HOST_PTR mapped; physical page pinning UNOBSERVED',
                'peer_transfers': 'NOT_RUN; use the explicit HIP inter-device collector'}
    finally:
        errors = []
        if mapped:
            errors.append(lib.clEnqueueUnmapMemObject(queue, host_buffer, mapped, 0, None, None))
            errors.append(lib.clFinish(queue))
        for release, value in reversed(owned):
            errors.append(release(value))
        if any(errors):
            raise ValueError('OpenCL benchmark resource cleanup failed')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--pci')
    mode.add_argument('--cpu-fixture', action='store_true')
    mode.add_argument('--describe', action='store_true')
    parser.add_argument('--bytes', type=int, default=1024**2)
    parser.add_argument('--repeats', type=int, default=5)
    parser.add_argument('--worker', action='store_true', help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.describe:
        print(json.dumps({'collector': 'OpenCL timed transfers and fixed FP32', 'operations': OPERATIONS,
                          'maximum_bytes': MAX_BYTES, 'gpu_execution': 'NOT_RUN'}))
        return
    if args.pci and not BDF.fullmatch(args.pci):
        parser.error('canonical PCI BDF required')
    try:
        bounds(args.bytes, args.repeats)
    except ValueError as exc:
        parser.error(str(exc))
    if not args.worker:
        try:
            child = subprocess.run([sys.executable, '-m', 'compute.opencl_bench', *sys.argv[1:], '--worker'],
                                   capture_output=True, timeout=90, check=False)
            sys.stdout.buffer.write(child.stdout)
            sys.stderr.buffer.write(child.stderr)
            raise SystemExit(child.returncode)
        except subprocess.TimeoutExpired:
            print(json.dumps({'status': 'FAIL', 'reason': 'OpenCL benchmark timeout', 'hardware_certification': 'NOT_RUN'}))
            raise SystemExit(1)
    try:
        print(json.dumps(benchmark(args.pci, args.cpu_fixture, args.bytes, args.repeats), indent=2, allow_nan=False))
    except (OSError, Unavailable) as exc:
        print(json.dumps({'status': 'BLOCKED', 'reason': str(exc), 'hardware_certification': 'NOT_RUN'}))
        raise SystemExit(2)
    except (ValueError, AttributeError) as exc:
        print(json.dumps({'status': 'FAIL', 'reason': str(exc), 'hardware_certification': 'NOT_RUN'}))
        raise SystemExit(1)


if __name__ == '__main__':
    main()
