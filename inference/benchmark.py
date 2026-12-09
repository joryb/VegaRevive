"""Streamed, device-bound llama.cpp benchmark using the existing locked small GGUF models."""
import argparse
from hashlib import sha256
import json
import math
import os
from pathlib import Path
import re
import subprocess
import time
from urllib.request import ProxyHandler, Request, build_opener

from .llama_lab import (LOCK, PROMPT, TOKEN_COUNT, acquire_model, binary_version, checked_tokens,
                        discover_vulkan, discover_vulkan_group, server_session)
from rocm.lab import LabError, ensure_outside_repo, hash_file, verify_file


class Blocked(RuntimeError):
    pass


def stream_completion(port, key, body, expected):
    request=Request(f'http://127.0.0.1:{port}/completion',data=json.dumps({**body,'stream':True}).encode(),
                    headers={'Authorization':'Bearer '+key,'Content-Type':'application/json'})
    opener=build_opener(ProxyHandler({}));start=time.perf_counter();first=None;tokens=[];final=None;size=0
    with opener.open(request,timeout=30) as response:
        while True:
            line=response.readline(65537)
            if not line:break
            size+=len(line)
            if len(line)>65536 or size>1024**2:raise ValueError('completion stream exceeded evidence bounds')
            if not line.strip():continue
            if not line.startswith(b'data: '):raise ValueError('unsupported completion stream record')
            payload=line[6:].strip()
            if payload==b'[DONE]':break
            row=json.loads(payload)
            if row.get('error'):raise ValueError('llama completion returned an error')
            if row.get('content') and first is None:first=time.perf_counter()-start
            emitted=row.get('tokens',[])
            if not isinstance(emitted,list) or any(type(t) is not int or t<0 for t in emitted):raise ValueError('invalid streamed token IDs')
            tokens.extend(emitted)
            if len(tokens)>TOKEN_COUNT:raise ValueError('too many completion tokens')
            if row.get('stop') is True:
                if final is not None:raise ValueError('multiple terminal completion records')
                final=row
    elapsed=time.perf_counter()-start
    checked_tokens(tokens,tokens,expected)
    if final is None or final.get('tokens_predicted')!=TOKEN_COUNT or first is None or not 0<first<=elapsed:
        raise ValueError('incomplete completion or invalid first-token timing')
    timing=final.get('timings',{})
    for key in ('prompt_ms','predicted_ms','prompt_per_second','predicted_per_second'):
        if type(timing.get(key)) not in (int,float) or not math.isfinite(timing[key]) or timing[key]<=0:
            raise ValueError('missing or invalid llama timing')
    if timing.get('predicted_n')!=TOKEN_COUNT or type(timing.get('prompt_n')) is not int or timing['prompt_n']<1:
        raise ValueError('completion timing counts differ from workload')
    return {'tokens':tokens,'time_to_first_content_seconds':first,'request_elapsed_seconds':elapsed,
            'server_timings':timing,'numerical_correctness':'PASS'}


def benchmark(cache,binaries,output,backend='cpu',precision='F32',bdf=None,repeats=3,configuration=None,
              hip_runtime_state=None):
    if backend not in ('cpu','vulkan','hip') or type(repeats) is not int or not 3<=repeats<=20:
        raise ValueError('supported backend and three to twenty repeats required')
    if 'HSA_OVERRIDE_GFX_VERSION' in os.environ:raise Blocked('architecture overrides are prohibited')
    if backend == 'hip' and hip_runtime_state is None:
        raise Blocked('registered native HIP llama runtime and attended PCI-bound stock validation required; no fallback')
    if (backend=='cpu' and bdf is not None) or (backend!='cpu' and bdf is None):raise ValueError('GPU BDF must match explicit backend selection')
    from .configuration import arguments
    arguments(configuration or {},gpu=backend!='cpu')
    lock=json.loads(LOCK.read_text())
    records={'F32':lock['model'],**lock['variants']}
    if precision not in records:raise Blocked('quantization is absent from the locked fixture; acquire and qualify it separately')
    cache=ensure_outside_repo(cache);output=ensure_outside_repo(output)
    record=records[precision];model=cache/record['file'];verify_file(model,record)
    workload_env = None
    build_commit = lock['llama_commit']
    if backend == 'hip':
        from control.sysfs import ControlError
        from control.thermal import require_live_supervision
        from vegarevive.__main__ import environment, private, runtime_for, runtime_names, selected_devices
        try:
            require_live_supervision()
        except ControlError as error:
            raise Blocked(str(error)) from error
        runtime = runtime_for(private(hip_runtime_state), 'hip')
        addresses = bdf if isinstance(bdf, list) else [bdf]
        cards = selected_devices(','.join(addresses), 'hip')
        if [card['identity']['bdf'] for card in cards] != addresses:
            raise ValueError('HIP numerical verification requires exact PCI BDFs')
        names = runtime_names(runtime, 'hip', cards)
        discovered = [{'name': name, 'bdf': address} for name, address in zip(names, addresses)]
        device = discovered if len(discovered) > 1 else discovered[0]
        server = Path(runtime['bin']) / 'llama-server'
        workload_env = environment(runtime, 'hip')
        version = runtime['version']
        embedded = re.search(r'commit ([0-9a-f]{7,40})\)', version)
        build_commit = embedded[1] if embedded else None
    else:
        server=binaries/'llama-server';version=binary_version(server,lock['llama_commit'])
    if backend=='vulkan':
        selected=bdf if isinstance(bdf,list) else [bdf]
        from control.access import inspect_device
        for address in selected:
            if inspect_device(address)['status']!='ACCESSIBLE':raise Blocked('selected BDF lacks its own accessible render node: '+address)
        discovered=discover_vulkan_group(binaries/'vr-vulkan-devices',selected)
        from .configuration import device_argument
        device_argument(discovered,configuration or {})
        device=discovered if len(discovered)>1 else discovered[0]
    elif backend == 'cpu':device=None
    output.mkdir(mode=0o700,parents=False,exist_ok=False)
    request_body={'prompt':PROMPT,'n_predict':TOKEN_COUNT,'seed':1,'temperature':0,'return_tokens':True,'cache_prompt':False}
    measurements=[];started=time.perf_counter();log=output/'llama-server.log';server_pid=[];peak_rss=[]
    def sample_rss():
        if not server_pid:return
        try:
            status=Path(f'/proc/{server_pid[0]}/status').read_text()
            match=re.search(r'^VmHWM:\s+([0-9]+) kB$',status,re.M)
            if match:peak_rss.append(int(match[1])*1024)
        except OSError:pass
    with server_session(server,model,log,output,device,observer=server_pid.append,configuration=configuration,
                        backend=backend,workload_env=workload_env) as(port,key):
        load_seconds=time.perf_counter()-started
        sample_rss()
        warmup=stream_completion(port,key,request_body,lock['expected_tokens'][precision])
        for _ in range(repeats):
            measurements.append(stream_completion(port,key,request_body,lock['expected_tokens'][precision]));sample_rss()
    contents=log.read_text(errors='replace')
    if backend!='cpu' and not re.search(r'offloaded [1-9][0-9]*/[1-9][0-9]* layers to GPU',contents):
        raise ValueError(f'explicit {backend} run did not offload any layers; reject CPU fallback')
    report={'schema':1,'status':'PASS','scope':'CPU_NUMERICAL_PASS' if backend=='cpu' else 'GPU_NUMERICAL_PASS',
            'benchmark_status':'PASS','backend':backend,'device':device,'hardware_certification':'NOT_RUN',
            'llama_commit':build_commit,'server_sha256':hash_file(server),'server_version':version,
            'model':{'file':model.name,'sha256':record['sha256'],'precision':precision},
            'workload':request_body,'configuration':configuration or {},'startup_including_model_load_seconds':load_seconds,'warmup_excluded':1,
            'measurements':measurements,'peak_vram_bytes':None,'gpu_utilization':None,'power_W':None,'energy_per_token_J':None,
            'host_peak_rss_bytes':max(peak_rss) if peak_rss else None,
            'host_peak_rss_scope':'observed server /proc VmHWM samples; unavailable on other operating systems',
            'unsupported_metrics':['device telemetry and power require supervised external collector'],
            'gpu_offload':'NOT_RUN' if backend=='cpu' else 'positive GPU offload log and exact selected BDF',
            'multi_gpu_utilization_validation':'NOT_RUN; requested device list and split weights do not establish use of every GPU',
            'server_log_sha256':hash_file(log)}
    (output/'result.json').write_text(json.dumps(report,indent=2,allow_nan=False)+'\n')
    return report


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('model_cache',type=Path);p.add_argument('--bin',type=Path)
    p.add_argument('--hip-runtime-state', type=Path, help='operator state containing the registered HIP runtime')
    p.add_argument('--backend',choices=('cpu','vulkan','hip'),required=True)
    p.add_argument('--precision',default='F32');p.add_argument('--pci',action='append');p.add_argument('--repeats',type=int,default=3)
    p.add_argument('--tensor-split',type=float,nargs='+')
    p.add_argument('--output',type=Path,required=True);p.add_argument('--context',type=int,default=256);p.add_argument('--batch',type=int,default=128);p.add_argument('--gpu-layers',type=int);p.add_argument('--kv-on-cpu',action='store_true');p.add_argument('--kv-precision',choices=('f16','f32'),default='f16');a=p.parse_args()
    if a.backend != 'hip' and a.bin is None:
        p.error('--bin is required for CPU or Vulkan benchmarks')
    config={'context':a.context,'batch':a.batch,'gpu_layers':a.gpu_layers if a.gpu_layers is not None else 0 if a.backend=='cpu' else 999,'kv_precision':a.kv_precision,'kv_on_cpu':a.kv_on_cpu}
    if a.tensor_split is not None:config.update(tensor_split=a.tensor_split,split_mode='layer')
    try:print(json.dumps(benchmark(a.model_cache,a.bin,a.output,a.backend,a.precision,a.pci,a.repeats,config,a.hip_runtime_state),indent=2,allow_nan=False))
    except Blocked as exc:
        print(json.dumps({'status':'BLOCKED','reason':str(exc),'hardware_certification':'NOT_RUN'}));raise SystemExit(2)
    except (OSError,ValueError,LabError,subprocess.SubprocessError) as exc:p.exit(2,f'LLM benchmark: {exc}\n')


if __name__=='__main__':main()
