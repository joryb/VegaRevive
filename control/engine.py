"""Cooperative, attended GPU benchmark queue with atomic card reservations.

Only source-owned collector commands are launched. Simulation is explicit;
physical jobs require independent Stock records and continuous monitoring.
No command here changes power, clocks, firmware or operating-system setup.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor, wait, FIRST_COMPLETED
import json
import os
from pathlib import Path
import re
import sys
import threading
from . import reservations
from .sysfs import ControlError, inventory
from .thermal import ThermalPolicy, SysfsSampler, KernelFaultMonitor, supervise
from .trial import record, lock
from validation import stock

ROOT=Path(__file__).resolve().parents[1]
KINDS={'hip-transfers','rccl','llama-vulkan'}
IDS=re.compile(r'[a-zA-Z0-9_-]{1,48}')


def validate(spec):
    if not isinstance(spec,dict) or set(spec)-{'id','kind','devices','bytes','repeats','binary','sha256','library_dirs','memory_bytes','fixture_fault','model_cache','configuration'}:
        raise ValueError('unknown workload field')
    if not isinstance(spec.get('id'),str) or not IDS.fullmatch(spec['id']) or spec.get('kind') not in KINDS:
        raise ValueError('known workload and bounded unique job ID required')
    from compute.opencl_bench import bounds
    bounds(spec.get('bytes'),spec.get('repeats'))
    selected=spec.get('devices')
    if (not isinstance(selected,list) or not 1<=len(selected)<=4 or
            any(not isinstance(d,dict) or set(d)!={'hip_index','bdf'} or type(d['hip_index']) is not int or not 0<=d['hip_index']<256
                or not isinstance(d['bdf'],str) or not re.fullmatch(r'[0-9a-f]{4}:[0-9a-f]{2}:[01][0-9a-f]\.[0-7]',d['bdf']) for d in selected)
            or len({d['bdf'] for d in selected})!=len(selected) or len({d['hip_index'] for d in selected})!=len(selected)):
        raise ValueError('one to four distinct device indices and PCI addresses required')
    if spec['kind']=='llama-vulkan':
        from inference.configuration import arguments
        if len(selected)!=1 or not isinstance(spec.get('model_cache'),str):raise ValueError('one device and explicit locked model cache required')
        arguments(spec.get('configuration',{}),gpu=True)
    if type(spec.get('memory_bytes')) is not int or spec['memory_bytes']<spec['bytes']*4:
        raise ValueError('explicit memory budget must cover at least four payload buffers per card')
    if spec.get('fixture_fault') not in (None,'incorrect','timeout','cleanup'):
        raise ValueError('unsupported synthetic failure')
    return selected


class Queue:
    def __init__(self,directory,*,simulation=False,boards=(),electrical_policy=None):
        if type(simulation) is not bool:raise ValueError('explicit boolean simulation mode required')
        self.directory=Path(directory).absolute();self.simulation=simulation;self.boards=list(map(Path,boards));self.guard=threading.Lock()
        self.electrical_policy=Path(electrical_policy) if electrical_policy is not None else None
        if self.directory.exists():stock.private_directory(self.directory)
        else:
            self.directory.mkdir(mode=0o700)
            stock.private_directory(self.directory)
        self.state=self.directory/'queue.json'
        self.reserved=self.directory/'reservations'
        self.reserved.mkdir(mode=0o700,exist_ok=True)
        if not self.state.exists():record(self.directory,'queue.json',{'schema':1,'simulation':simulation,'jobs':{},'owner':None})
        if self.read()['simulation'] is not simulation:raise ValueError('queue evidence mode cannot change')

    def read(self):
        value=stock.document(self.state)
        if value.get('schema')!=1 or type(value.get('simulation')) is not bool or not isinstance(value.get('jobs'),dict):raise ValueError('malformed queue')
        return value

    def mutate(self,callback):
        with self.guard,lock(self.directory/'state-lock'):
            value=self.read();result=callback(value);record(self.directory,'queue.json',value);return result

    def submit(self,spec):
        validate(spec)
        if not self.simulation and (not all(isinstance(spec.get(k),str) and spec[k] for k in ('binary','sha256')) or
                                   not isinstance(spec.get('library_dirs'),list) or not spec['library_dirs'] or
                                   any(not isinstance(p,str) for p in spec['library_dirs'])):
            raise ValueError('physical jobs require explicit compiled binary hash and isolated runtime paths')
        if not self.simulation and spec.get('fixture_fault') is not None:raise ValueError('synthetic failure flags cannot enter a physical queue')
        def add(value):
            if spec['id'] in value['jobs'] or len(value['jobs'])>=128:raise ValueError('duplicate job or queue limit')
            value['jobs'][spec['id']]={'spec':spec,'status':'QUEUED','hardware_certification':'NOT_RUN',
                                     'scope':'synthetic' if self.simulation else 'attended_physical_request'}
            return value['jobs'][spec['id']]
        return self.mutate(add)

    def cancel(self,job):
        if not IDS.fullmatch(job) or job not in self.read()['jobs']:raise ValueError('unknown job')
        path=self.directory/('cancel-'+job)
        if not path.exists():path.touch(mode=0o600,exist_ok=False)
        return {'status':'CANCEL_REQUESTED','job':job}

    def cards(self,spec):
        if self.simulation:
            return [{'identity':{'bdf':d['bdf']},'fingerprint':'synthetic-'+d['bdf'],
                     'access':{'bdf':d['bdf'],'status':'ACCESSIBLE','identity':{},'render':{'status':'PASS'},'kfd':{'status':'PASS'}},
                     'telemetry':{'mem_info_vram_total':str(16*1024**3),'mem_info_vram_used':'0','numa_node':'0'}} for d in spec['devices']],None
        if os.geteuid()==0:raise ControlError('run attended GPU workloads as an unprivileged operator')
        live={d['identity']['bdf']:d for d in inventory()['devices']};qualified={};states=[]
        for path in self.boards:
            state=stock.load(path)
            states.append(state)
            if not stock.plan(state)['stock_baseline_complete']:raise ControlError('each selected card needs its independent Stock baseline')
            device=stock.selected_device(state);bdf=device.path.name
            if bdf in qualified:raise ControlError('ambiguous duplicate physical Stock identity')
            policy=state.get('monitoring_policy')
            if not isinstance(policy,dict):raise ControlError('qualified card has no monitoring policy')
            qualified[bdf]=(SysfsSampler(device,policy['tach'],KernelFaultMonitor(bdf)),
                             ThermalPolicy.from_document(policy['document'],state['board'],device.fingerprint()))
        fleet=[d for d in live.values() if d['identity'].get('device') in ('0x6860','0x6861')]
        # Reserve every installed card at its independently reviewed envelope,
        # including idle/excluded cards. Independent jobs share this worst-case
        # fleet calculation rather than each spending the host budget afresh.
        if len(fleet)>=3 or self.electrical_policy is not None:
            if self.electrical_policy is None:raise ControlError('three-card physical hosts require a reviewed fleet electrical policy')
            from .electrical import ElectricalBudget
            budget=ElectricalBudget(stock.document(self.electrical_policy,64*1024))
            electrical=budget.assess(fleet);budget.bind_monitoring(states)
            if electrical['status']!='PASS':raise ControlError(electrical['reason'])
            if any(key not in state['passed'] for state in states for key in ('vram','transfers')):
                raise ControlError('three-card fleet requires every independent VRAM and transfer qualification')
        from .access import accessible
        chosen=[d['bdf'] for d in spec['devices']]
        if any(bdf not in live or not accessible(live[bdf],hip=spec['kind']!='llama-vulkan') for bdf in chosen):raise ControlError('selected card lacks its own live render/KFD access')
        if set(chosen)-qualified.keys() or set(chosen)-live.keys():raise ControlError('selected device unavailable or not independently qualified')
        monitors=[qualified[bdf] for bdf in chosen]
        class Combined:
            maximum_age_s=min(policy.maximum_age_s for sampler,policy in monitors)
            def check(self,sample,now):
                if not isinstance(sample,dict) or len(sample.get('cards',[]))!=len(monitors):raise ControlError('missing selected-card observations')
                for row,(_,policy) in zip(sample['cards'],monitors):policy.check(row,now)
                return sample
        return [live[bdf] for bdf in chosen],(lambda:{'cards':[sampler() for sampler,policy in monitors]},Combined())

    def execute(self,spec,monitor,work):
        canceled=lambda:(self.directory/('cancel-'+spec['id'])).exists()
        if self.simulation:
            import time
            for _ in range(4):
                if canceled():return {'status':'CANCELED','scope':'synthetic','cleanup':{'status':'PASS'}}
                time.sleep(.01)
            fault=spec.get('fixture_fault');status={None:'PASS','incorrect':'FAIL','timeout':'TIMEOUT','cleanup':'FAIL'}[fault]
            return {'status':status,'scope':'synthetic','cleanup':{'status':'FAIL' if fault=='cleanup' else 'PASS'},'hardware_certification':'NOT_RUN'}
        from hip.collectors import validate_result
        binary=Path(spec['binary'])
        # The kind selects the expected native collector identity. The shared
        # launcher verifies the exact binary hash and resulting device list.
        from hashlib import file_digest
        if binary.is_symlink() or not binary.is_file():raise ValueError('regular compiled collector required')
        with binary.open('rb') as handle:actual=file_digest(handle,'sha256').hexdigest()
        if actual!=spec['sha256']:raise ValueError('collector binary digest differs')
        if spec['kind']=='llama-vulkan':
            if binary.name!='llama-server':raise ValueError('registered LLM executable must be llama-server')
            from inference.configuration import arguments
            from validation.stock import numerical_result
            command=[sys.executable,'-m','inference.benchmark',spec['model_cache'],'--bin',str(binary.resolve().parent),
                     '--backend','vulkan','--pci',spec['devices'][0]['bdf'],'--output',str(work/'inference-output')]
            config=spec.get('configuration',{})
            for field in ('context','batch','gpu_layers','kv_precision'):
                if field in config:command+=['--'+field.replace('_','-'),str(config[field])]
            if config.get('kv_on_cpu'):command.append('--kv-on-cpu')
            sampler,policy=monitor
            result=supervise(command,180,sampler,policy,work,canceled=canceled)
            if result['status']=='PASS' and not numerical_result('inference',result,spec['devices'][0]['bdf']):
                result.update(status='FAIL',failure='LLM output did not reproduce device-bound golden tokens')
            result['scope']='attended_gpu_inference';return result
        startup=__import__('subprocess').run([str(binary.resolve()),'--describe'],capture_output=True,timeout=10,check=True)
        description=json.loads(startup.stdout)
        expected={'hip-transfers':'hip-transfers','rccl':'rccl-numerical'}[spec['kind']]
        if description.get('collector')!=expected:raise ValueError('binary collector kind differs from registered job')
        command=[sys.executable,'-m','hip.collectors','--inherit-supervision',str(binary.resolve()),'--sha256',actual,
                 '--bytes',str(spec['bytes']),'--repeats',str(spec['repeats']),'--output',str(work/'native-output')]
        for d in spec['devices']:command+=['--device',str(d['hip_index']),d['bdf']]
        for directory in spec['library_dirs']:command+=['--library-dir',directory]
        sampler,policy=monitor
        result=supervise(command,180,sampler,policy,work,canceled=canceled)
        if result['status']=='PASS':validate_result(result['result'],[(d['hip_index'],d['bdf']) for d in spec['devices']])
        result['scope']='attended_gpu_collector';return result

    def run(self,*,attended=False,concurrency=4):
        if type(concurrency) is not int or not 1<=concurrency<=8:raise ValueError("one to eight independent workers required")
        if not self.simulation and not attended:raise ValueError('physical dispatch requires an attending operator')
        with lock(self.directory/'dispatch-lock'):
            current=self.read()
            if any(r['status']=='RUNNING' for r in current['jobs'].values()):raise ControlError('interrupted queue requires explicit recovery')
            active={}
            with ThreadPoolExecutor(max_workers=concurrency) as pool:
                while True:
                    queued=[r['spec'] for r in self.read()['jobs'].values() if r['status']=='QUEUED']
                    for spec in queued:
                        if (self.directory/('cancel-'+spec['id'])).exists():
                            self.mutate(lambda v,s=spec:v['jobs'][s['id']].update(status='CANCELED'));continue
                        if len(active)>=concurrency:break
                        allocation=None
                        try:
                            cards,monitor=self.cards(spec)
                            if any(int(card['telemetry']['mem_info_vram_total'])-int(card['telemetry']['mem_info_vram_used'])<spec['memory_bytes'] for card in cards):
                                raise ControlError('insufficient measured free VRAM for the declared workload budget')
                            requests=[{'job':spec['id']+'-'+str(n),'bytes':spec['memory_bytes']} for n,d in enumerate(spec['devices'])]
                            # Restrict candidates to the exact selected set. Reservation placement is exclusive per card.
                            allocation=reservations.reserve(self.reserved,cards,requests)
                            if allocation['status']!='PASS':continue
                            work=self.directory/('work-'+spec['id']);work.mkdir(mode=0o700)
                            self.mutate(lambda v,s=spec,a=allocation:v['jobs'][s['id']].update(status='RUNNING',reservation_id=a['reservation_id']))
                            active[pool.submit(self.execute,spec,monitor,work)]=(spec,allocation['reservation_id'])
                        except (OSError,ValueError,ControlError) as exc:
                            if allocation and allocation.get('reservation_id'):
                                reservations.release(self.reserved,allocation['reservation_id'])
                            self.mutate(lambda v,s=spec,e=str(exc):v['jobs'][s['id']].update(status='BLOCKED',reason=e))
                    if not active:break
                    done,_=wait(active,return_when=FIRST_COMPLETED)
                    for future in done:
                        spec,reservation=active.pop(future)
                        try:result=future.result()
                        except Exception as exc:result={'status':'FAIL','reason':str(exc),'cleanup':{'status':'FAIL'}}
                        if result.get('cleanup',{}).get('status')=='PASS':reservations.release(self.reserved,reservation)
                        self.mutate(lambda v,s=spec,r=result:v['jobs'][s['id']].update(status=r['status'],result=r))
            return self.read()

    def recover(self,*,confirmed_processes_stopped=False):
        if not confirmed_processes_stopped:raise ValueError('explicit confirmation that owned workloads stopped is required')
        with lock(self.directory/'dispatch-lock'):
            value=self.read()
            for row in value['jobs'].values():
                if row.get('reservation_id') and row['reservation_id'] in reservations.load(self.reserved):
                    if not self.simulation:self.cards(row['spec'])
                    reservations.release(self.reserved,row['reservation_id'])
                if row['status']=='RUNNING':row.update(status='FAIL',reason='interrupted dispatch; do not reuse its results')
            record(self.directory,'queue.json',value)
            return {'status':'PASS','scope':'cooperative reservation recovery','hardware_certification':'NOT_RUN'}


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('directory',type=Path);p.add_argument('--simulation',action='store_true');p.add_argument('--board',action='append',type=Path,default=[])
    p.add_argument('--electrical-policy',type=Path,help='independently reviewed complete installed-fleet DC reservation policy')
    sub=p.add_subparsers(dest='action',required=True)
    submit=sub.add_parser('submit');submit.add_argument('manifest',type=Path)
    sub.add_parser('show');run=sub.add_parser('run');run.add_argument('--attended',action='store_true');run.add_argument('--concurrency',type=int,default=4)
    cancel=sub.add_parser('cancel');cancel.add_argument('job')
    recovery=sub.add_parser('recover');recovery.add_argument('--owned-processes-stopped',action='store_true',required=True)
    a=p.parse_args()
    try:
        q=Queue(a.directory,simulation=a.simulation,boards=a.board,electrical_policy=a.electrical_policy)
        result=q.submit(stock.document(a.manifest)) if a.action=='submit' else q.read() if a.action=='show' else q.run(attended=a.attended,concurrency=a.concurrency) if a.action=='run' else q.cancel(a.job) if a.action=='cancel' else q.recover(confirmed_processes_stopped=a.owned_processes_stopped)
        print(json.dumps(result,indent=2,allow_nan=False))
    except (OSError,ValueError,ControlError) as exc:p.exit(2,f'Compute queue: {exc}\n')


if __name__=='__main__':main()
