"""Synthetic ABI, CPU reference and collector validation tests; no physical GPU admission."""
import ctypes as C
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from compute.opencl_bench import benchmark, bounds, sample_report
from hip.collectors import launch, validate_result

ROOT = Path(__file__).resolve().parents[1]


class FakeOpenCL:
    def __init__(self, ignored=False, corrupt=False, bad_clock=False, cleanup_error=False):
        self.memory={};self.next=10;self.kernel_buffer=None;self.ignored=ignored;self.corrupt=corrupt
        self.bad_clock=bad_clock;self.cleanup_error=cleanup_error;self.released=[];self.unmapped=False
    def clCreateContext(self,*args):return 1
    def clCreateCommandQueue(self,*args):return 2
    def clCreateBuffer(self,context,flags,size,host,status):
        self.next+=1;self.memory[self.next]=C.create_string_buffer(size);return self.next
    def clCreateProgramWithSource(self,*args):return 3
    def clBuildProgram(self,*args):return 0
    def clCreateKernel(self,*args):return 4
    def clEnqueueMapBuffer(self,queue,memory,*args):return C.addressof(self.memory[memory])
    def clEnqueueUnmapMemObject(self,*args):self.unmapped=True;return 0
    def clSetKernelArg(self,kernel,index,size,ptr):self.kernel_buffer=ptr._obj.value;return 0
    def event(self,pointer):
        if pointer:pointer._obj.value=123
    def clEnqueueWriteBuffer(self,queue,target,blocking,offset,size,source,wait_count,wait,event):
        if not (self.ignored and event):C.memmove(C.addressof(self.memory[target])+offset,source,size)
        self.event(event);return 0
    def clEnqueueReadBuffer(self,queue,source,blocking,offset,size,target,wait_count,wait,event):
        C.memmove(target,C.addressof(self.memory[source])+offset,size);self.event(event);return 0
    def clEnqueueCopyBuffer(self,queue,source,target,a,b,size,count,wait,event):
        C.memmove(self.memory[target],self.memory[source],size);self.event(event);return 0
    def clEnqueueNDRangeKernel(self,queue,kernel,dims,offset,width,local,count,wait,event):
        elements=width._obj.value;out=(C.c_float*elements).from_buffer(self.memory[self.kernel_buffer])
        for i in range(elements):out[i]=i*2+1
        if self.corrupt:out[0]=float('nan')
        self.event(event);return 0
    def clGetEventProfilingInfo(self,event,key,size,out,length):out._obj.value=1000 if key==0x1282 or self.bad_clock else 1001000;return 0
    def clFinish(self,*args):return 0
    def clReleaseEvent(self,event):self.released.append('Event');return 1 if self.cleanup_error else 0
    def clReleaseKernel(self,*args):self.released.append('Kernel');return 0
    def clReleaseProgram(self,*args):self.released.append('Program');return 0
    def clReleaseMemObject(self,*args):self.released.append('MemObject');return 0
    def clReleaseCommandQueue(self,*args):self.released.append('CommandQueue');return 0
    def clReleaseContext(self,*args):self.released.append('Context');return 0


class OpenCLMeasurements(unittest.TestCase):
    def run_fixture(self,api):
        identity={'device_type':2,'vendor_id':0,'pci':None,'vram_bytes':1024**3}
        with patch('compute.opencl_bench.library',return_value=api),patch('compute.opencl_bench.extensions'),patch('compute.opencl_bench.devices',return_value=[(1,identity)]):
            return benchmark(cpu=True,size=4096,repeats=3)
    def test_timed_operations_verify_each_trial_and_cleanup(self):
        api=FakeOpenCL();result=self.run_fixture(api)
        self.assertEqual(result['scope'],'CPU_FIXTURE_EXECUTION')
        self.assertEqual(result['hardware_certification'],'NOT_RUN')
        self.assertEqual(len(result['measurements']),5)
        self.assertTrue(all(len(r['samples'])==3 for r in result['measurements']))
        self.assertEqual(len([r for r in api.released if r=='Event']),20)
        self.assertEqual(api.released[-1],'Context');self.assertTrue(api.unmapped)
    def test_ignored_writes_nan_bad_clocks_and_failed_cleanup_rejected(self):
        for field in ('ignored','corrupt','bad_clock','cleanup_error'):
            with self.subTest(field=field):
                api=FakeOpenCL(**{field:True})
                with self.assertRaises(ValueError):self.run_fixture(api)
                self.assertTrue(api.unmapped);self.assertEqual(api.released[-1],'Context')
    def test_sizes_repetitions_and_invalid_measurements_rejected(self):
        for size,repeats in ((True,3),(4097,3),(2**30,3),(4096,2),(4096,51)):
            with self.assertRaises(ValueError):bounds(size,repeats)
        for seconds in (float('nan'),float('inf'),0,-1,True):
            with self.assertRaises(ValueError):sample_report('host_to_device',4096,[{'host_seconds':seconds,'device_seconds':1,'correct':True}]*3)


class NativeCollectorLauncher(unittest.TestCase):
    def record(self):
        return {'status':'PASS','scope':'physical_gpu_execution','architecture':'gfx900','hardware_certification':'NOT_RUN',
                'devices':[{'hip_index':0,'bdf':'0000:03:00.0'}],
                'measurements':[{'status':'PASS','correctness':'PASS','payload_bytes_per_trial':1000,
                                 'seconds':[1,2,3],'median_seconds':2,'payload_GB_per_s':5e-7}]}
    def test_selection_architecture_scope_and_bandwidth_are_bound(self):
        good=self.record();self.assertEqual(validate_result(good,[(0,'0000:03:00.0')]),good)
        for key,value in [('architecture','gfx1100'),('scope','synthetic'),('hardware_certification','PASS'),('devices',[])]:
            bad=deepcopy(good);bad[key]=value
            with self.assertRaises(ValueError):validate_result(bad,[(0,'0000:03:00.0')])
        for key,value in [('seconds',[1,float('nan'),3]),('payload_GB_per_s',2),('correctness','FAIL')]:
            bad=deepcopy(good);bad['measurements'][0][key]=value
            with self.assertRaises(ValueError):validate_result(bad,[(0,'0000:03:00.0')])
    def test_digest_ambiguity_and_access_gate_without_execution(self):
        with tempfile.TemporaryDirectory() as directory:
            binary=Path(directory)/'collector';binary.write_bytes(b'not executable')
            digest=sha256(binary.read_bytes()).hexdigest()
            with self.assertRaises(ValueError):launch(binary,'f'*64,[Path(directory)],[(0,'0000:03:00.0')],4096,3,Path(directory)/'output')
            with self.assertRaises(ValueError):launch(binary,digest,[Path(directory)],[(0,'0000:03:00.0'),(0,'0000:04:00.0')],4096,3,Path(directory)/'output')
            with patch('hip.collectors.os.access',return_value=False):
                report=launch(binary,digest,[Path(directory)],[(0,'0000:03:00.0')],4096,3,Path(directory)/'output')
            self.assertEqual(report['status'],'BLOCKED');self.assertFalse((Path(directory)/'output').exists())
    def test_timeout_and_malformed_process_results_never_pass(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            for name,source in [('timeout','import time; time.sleep(30)'),('badjson','print("not JSON evidence")')]:
                with self.subTest(name=name):
                    binary=root/name;binary.write_text('#!/usr/bin/python3\n'+source+'\n');binary.chmod(0o700)
                    digest=sha256(binary.read_bytes()).hexdigest()
                    with patch('hip.collectors.os.access',return_value=True),patch('control.access.inspect_device',return_value={'status':'ACCESSIBLE','kfd':{'status':'PASS'}}):
                        result=launch(binary,digest,[root],[(0,'0000:03:00.0')],4096,3,root/(name+'-out'),timeout=1)
                    self.assertEqual(result['status'],'FAIL')
                    self.assertEqual(result['hardware_certification'],'NOT_RUN')
                    self.assertTrue((root/(name+'-out')/'result.json').is_file())
    @unittest.skipUnless(shutil.which('c++'),'CPU C++ compiler not available')
    def test_rccl_cpu_oracle_against_independent_vector_collectives(self):
        source=r'''
#include "rccl_reference.hpp"
#include <vector>
#include <cassert>
int main(){for(int n=1;n<=4;++n){const size_t count=19;std::vector<std::vector<float>> inputs(n,std::vector<float>(count*n));
for(int r=0;r<n;++r)for(size_t i=0;i<count*n;++i)inputs[r][i]=r*100+i%17;
for(int r=0;r<n;++r)for(size_t i=0;i<count;++i){float all=0,scatter=0;for(int rank=0;rank<n;++rank){all+=inputs[rank][i];scatter+=inputs[rank][r*count+i];}
assert(reference("all_reduce",r,i,n,count)==all);assert(reference("reduce_scatter",r,i,n,count)==scatter);
assert(reference("broadcast",r,i,n,count)==inputs[0][i]);assert(reference("point_to_point",r,i,n,count)==inputs[(r+n-1)%n][i]);}
for(int r=0;r<n;++r)for(size_t i=0;i<count*n;++i)assert(reference("all_gather",r,i,n,count)==inputs[i/count][i%count]);}
}'''
        with tempfile.TemporaryDirectory() as directory:
            cpp=Path(directory)/'oracle.cpp';binary=Path(directory)/'oracle';cpp.write_text(source)
            subprocess.run(['c++','-std=c++17','-O2','-I',str(ROOT/'hip'),str(cpp),'-o',str(binary)],check=True,capture_output=True,timeout=30)
            subprocess.run([binary],check=True,capture_output=True,timeout=10)


if __name__=='__main__':unittest.main()
