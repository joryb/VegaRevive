"""Explicit-device OpenCL numerical probe shared by Windows and Linux.

ABI constants and signatures follow Khronos OpenCL-Headers. PCI selection
requires cl_khr_pci_bus_info; unsupported identity queries never guess.
"""
import argparse
import ctypes as C
from hashlib import sha256
import json
import os
import re
import subprocess
import sys

KERNEL = b'__kernel void probe(__global float *out) { size_t i=get_global_id(0); out[i]=(float)i*2.0f+1.0f; }'
BDF = re.compile(r"[0-9a-f]{4}:[0-9a-f]{2}:[01][0-9a-f]\.[0-7]")
P = C.c_void_p
U = C.c_uint
S = C.c_size_t
I = C.c_int
Q = C.c_ulonglong


class Unavailable(ValueError):
    """The explicitly requested device or identity interface is unavailable."""


def check(code):
    if code != 0:
        raise ValueError(f"OpenCL operation failed ({code})")


def library():
    lib = C.WinDLL("OpenCL.dll", winmode=0x800) if os.name == "nt" else C.CDLL("libOpenCL.so.1")
    declarations = {
        'clGetPlatformIDs': (I, [U, P, P]),
        'clGetDeviceIDs': (I, [P, Q, U, P, P]),
        'clGetDeviceInfo': (I, [P, U, S, P, P]),
        'clCreateContext': (P, [P, U, P, P, P, P]),
        'clCreateCommandQueue': (P, [P, P, Q, P]),
        'clCreateBuffer': (P, [P, Q, S, P, P]),
        'clCreateProgramWithSource': (P, [P, U, P, P, P]),
        'clBuildProgram': (I, [P, U, P, C.c_char_p, P, P]),
        'clGetProgramBuildInfo': (I, [P, P, U, S, P, P]),
        'clCreateKernel': (P, [P, C.c_char_p, P]),
        'clSetKernelArg': (I, [P, U, S, P]),
        'clEnqueueNDRangeKernel': (I, [P, P, U, P, P, P, U, P, P]),
        'clEnqueueReadBuffer': (I, [P, P, U, S, S, P, U, P, P]),
        'clFinish': (I, [P]),
    }
    for name in ('Context', 'CommandQueue', 'MemObject', 'Program', 'Kernel'):
        declarations['clRelease'+name] = (I, [P])
    for name, (restype, args) in declarations.items():
        function = getattr(lib, name)
        function.restype, function.argtypes = restype, args
    return lib


def info(lib, device, key):
    length = S()
    check(lib.clGetDeviceInfo(device, key, 0, None, C.byref(length)))
    if not 0 < length.value <= 1024**2:
        raise ValueError('OpenCL property size exceeds bounds')
    value = C.create_string_buffer(length.value)
    check(lib.clGetDeviceInfo(device, key, length, value, None))
    return value.raw


def text_info(lib, device, key):
    return info(lib, device, key).rstrip(b'\0').decode('utf-8', 'replace')


def devices(lib):
    count = U()
    code = lib.clGetPlatformIDs(0, None, C.byref(count))
    if code == -1001:
        return []
    check(code)
    if count.value > 64:
        raise ValueError('OpenCL platform count exceeds bounds')
    platforms = (P*count.value)()
    if count.value:
        check(lib.clGetPlatformIDs(count, platforms, None))
    result = []
    for platform in platforms:
        number = U()
        code = lib.clGetDeviceIDs(platform, 0xffffffff, 0, None, C.byref(number))
        if code == -1:
            continue
        check(code)
        if number.value > 64:
            raise ValueError('OpenCL device count exceeds bounds')
        handles = (P*number.value)()
        check(lib.clGetDeviceIDs(platform, 0xffffffff, number, handles, None))
        for handle in handles:
            extensions = text_info(lib, handle, 0x1030).split()
            pci = None
            if 'cl_khr_pci_bus_info' in extensions:
                raw = info(lib, handle, 0x410f)
                if len(raw) != 16:
                    raise ValueError('Invalid OpenCL PCI property length')
                domain, bus, device, function = (U*4).from_buffer_copy(raw)
                pci = f'{domain:04x}:{bus:02x}:{device:02x}.{function:x}'
            result.append((handle, {
                'name': text_info(lib, handle, 0x102b),
                'driver_version': text_info(lib, handle, 0x102d),
                'opencl_version': text_info(lib, handle, 0x102f),
                'vendor_id': int.from_bytes(info(lib, handle, 0x1001), sys.byteorder),
                'device_type': int.from_bytes(info(lib, handle, 0x1000), sys.byteorder),
                'vram_bytes': int.from_bytes(info(lib, handle, 0x101f), sys.byteorder),
                'pci': pci, 'native_architecture_verification': 'NOT_RUN'}))
    return result


def select(rows, pci, cpu):
    if cpu:
        matches = [(h, d) for h, d in rows if d['device_type'] == 2]
    else:
        matches = [(h, d) for h, d in rows if d['pci'] == pci and d['device_type'] == 4 and d['vendor_id'] == 0x1002]
    if len(matches) != 1:
        raise Unavailable('Exactly one explicitly selected OpenCL device is required')
    return matches[0]


def run(pci=None, cpu=False, listing=False):
    lib = library()
    rows = devices(lib)
    if listing:
        return {'status': 'PASS', 'scope': 'read_only_opencl_inventory', 'devices': [d for h, d in rows],
                'physical_gpu_execution': 'NOT_RUN'}
    handle, identity = select(rows, pci, cpu)
    acquired = []
    error = I()
    def own(kind, value):
        check(error.value)
        if not value:
            raise ValueError('OpenCL returned a null resource')
        acquired.append((getattr(lib, 'clRelease'+kind), value))
        return value
    try:
        handles = (P*1)(handle)
        context = own('Context', lib.clCreateContext(None, 1, handles, None, None, C.byref(error)))
        queue = own('CommandQueue', lib.clCreateCommandQueue(context, handle, 0, C.byref(error)))
        output = (C.c_float*64)()
        buffer = own('MemObject', lib.clCreateBuffer(context, 1 | 32, C.sizeof(output), output, C.byref(error)))
        source = (C.c_char_p*1)(KERNEL)
        program = own('Program', lib.clCreateProgramWithSource(context, 1, source, None, C.byref(error)))
        code = lib.clBuildProgram(program, 1, handles, b'-cl-std=CL1.2', None, None)
        if code:
            size = S()
            check(lib.clGetProgramBuildInfo(program, handle, 0x1183, 0, None, C.byref(size)))
            if size.value > 65536:
                raise ValueError(f'OpenCL build failed ({code}); build log exceeds 64 KiB')
            log = C.create_string_buffer(size.value)
            check(lib.clGetProgramBuildInfo(program, handle, 0x1183, size, log, None))
            raise ValueError(f'OpenCL build failed ({code}): {log.value.decode("utf-8", "replace")}')
        kernel = own('Kernel', lib.clCreateKernel(program, b'probe', C.byref(error)))
        argument = P(buffer)
        check(lib.clSetKernelArg(kernel, 0, C.sizeof(argument), C.byref(argument)))
        global_size = S(64)
        check(lib.clEnqueueNDRangeKernel(queue, kernel, 1, None, C.byref(global_size), None, 0, None, None))
        check(lib.clEnqueueReadBuffer(queue, buffer, 1, 0, C.sizeof(output), output, 0, None, None))
        check(lib.clFinish(queue))
        if list(output) != [float(i*2+1) for i in range(64)]:
            raise ValueError('OpenCL numerical mismatch')
        return {'status': 'PASS', 'scope': 'cpu_fixture' if cpu else 'physical_gpu',
                'device': identity, 'checked_elements': 64, 'kernel_sha256': sha256(KERNEL).hexdigest(),
                'hardware_certification': 'NOT_RUN', 'cpu_fallback': cpu}
    finally:
        release_errors = []
        for release, resource in reversed(acquired):
            code = release(resource)
            if code:
                release_errors.append(code)
        if release_errors:
            raise ValueError(f'OpenCL resource release failed: {release_errors}')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--pci')
    mode.add_argument('--cpu-fixture', action='store_true')
    mode.add_argument('--list', action='store_true')
    parser.add_argument('--worker', action='store_true', help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.pci and not BDF.fullmatch(args.pci):
        parser.error('canonical PCI BDF required')
    if not args.worker:
        try:
            result = subprocess.run([sys.executable, '-m', 'compute.opencl_probe', *sys.argv[1:], '--worker'],
                                    capture_output=True, timeout=45, check=False)
            sys.stdout.buffer.write(result.stdout)
            sys.stderr.buffer.write(result.stderr)
            raise SystemExit(result.returncode)
        except subprocess.TimeoutExpired:
            print(json.dumps({'status': 'FAIL', 'reason': 'OpenCL probe timeout', 'hardware_certification': 'NOT_RUN'}))
            raise SystemExit(1)
    try:
        print(json.dumps(run(args.pci, args.cpu_fixture, args.list), indent=2))
    except (OSError, Unavailable) as exc:
        print(json.dumps({'status': 'BLOCKED', 'reason': str(exc), 'hardware_certification': 'NOT_RUN'}))
        raise SystemExit(2)
    except (ValueError, AttributeError) as exc:
        print(json.dumps({'status': 'FAIL', 'reason': str(exc), 'hardware_certification': 'NOT_RUN'}))
        raise SystemExit(1)


if __name__ == '__main__':
    main()
