"""Explicit trusted-module pipeline and output-sharded linear execution.

CPU references execute real tensor operations, not simulated GPU calls. GPU API
users must supply a live safety callback and use the existing attended supervisor.
No model loader, network endpoint or arbitrary shell command is exposed here.
"""
import time


class Session:
    def __init__(self, bindings=(), *, cpu_reference=False, attended=False, safety_check=None, reference_partitions=1):
        import torch
        if type(cpu_reference) is not bool:raise ValueError('explicit reference mode required')
        self.torch=torch;self.events=[];self.cpu=cpu_reference;self.safety=safety_check;self.bindings=list(bindings)
        if cpu_reference:
            if bindings or attended:raise ValueError('CPU reference cannot claim physical device bindings')
            if type(reference_partitions) is not int or not 1<=reference_partitions<=4:raise ValueError('one to four logical CPU reference partitions required')
            self.devices=[torch.device('cpu')]*reference_partitions;return
        if reference_partitions!=1:raise ValueError('logical CPU partitions cannot stand in for physical devices')
        if not attended or not callable(safety_check) or not 1<=len(bindings)<=4:
            raise ValueError('attended operation and continuous live safety checks required')
        if len({b['bdf'] for b in bindings})!=len(bindings) or len({b['hip_index'] for b in bindings})!=len(bindings):
            raise ValueError('unambiguous per-device HIP indexes and BDFs required')
        from rocm.torch_probe import select_device
        self.devices=[]
        for b in bindings:
            from validation.stock import load,selected_device
            state=load(b['stock_state'])
            if not {'torch','thermal_30m'}<=set(state['passed']) or selected_device(state).path.name!=b['bdf']:
                raise ValueError('per-board Stock Torch and sustained thermal baseline required')
            self.devices.append(select_device(torch,b['hip_index'],b['bdf']))
        self.check()

    def check(self):
        if not self.cpu:
            if self.safety() is not True:raise RuntimeError('live safety admission lost')
            from rocm.torch_probe import select_device
            for b,device in zip(self.bindings,self.devices):
                if select_device(self.torch,b['hip_index'],b['bdf'])!=device:raise RuntimeError('device binding changed')

    def transfer(self, tensor, target, *, max_bytes):
        torch=self.torch
        if target not in self.devices or type(max_bytes) is not int or max_bytes<=0:raise ValueError('admitted destination and bounded transfer required')
        if tensor.dtype not in (torch.float16,torch.float32):raise ValueError('pipeline supports explicit FP16/FP32 tensors only')
        if tensor.numel()*tensor.element_size()>max_bytes:raise ValueError('transfer exceeds admitted host buffer')
        self.check();started=time.perf_counter()
        if tensor.device==target:return tensor
        # Blocking copies are deliberate: no unqualified P2P assumption. Record
        # both device legs and host allocation; pinned/async paths are not claimed.
        host=tensor.detach().to('cpu',copy=True)
        out=host.to(target,copy=True)
        if target.type=='cuda':torch.cuda.synchronize(target)
        self.events.append({'kind':'transfer','path':'host-staged','bytes':host.numel()*host.element_size(),
                            'seconds':time.perf_counter()-started,'source':str(tensor.device),'destination':str(target)})
        self.check();return out

    def pipeline(self, modules, tensor, allocation, *, max_transfer_bytes):
        if len(modules)!=len(allocation) or not modules:raise ValueError('one allocation per trusted module required')
        if any(type(i) is not int or not 0<=i<len(self.devices) for i in allocation):raise ValueError('unknown device allocation')
        torch=self.torch
        with torch.inference_mode():
            for module,index in zip(modules,allocation):
                self.check();target=self.devices[index]
                parameters=list(module.parameters())+list(module.buffers())
                if any(p.device!=target for p in parameters):raise ValueError('module must already be placed on its admitted device')
                tensor=self.transfer(tensor,target,max_bytes=max_transfer_bytes)
                started=time.perf_counter();tensor=module(tensor)
                if not isinstance(tensor,torch.Tensor) or tensor.device!=target or tensor.dtype not in (torch.float16,torch.float32):raise ValueError('module returned a wrong-device/non-tensor/unsupported-precision value')
                if not bool(torch.isfinite(tensor).all()):raise ValueError('nonfinite pipeline output')
                if target.type=='cuda':torch.cuda.synchronize(target)
                self.events.append({'kind':'component','partition':index,'device':str(target),'seconds':time.perf_counter()-started})
                self.check()
        return tensor,self.report()

    def sharded_linear(self, tensor, weights, *, max_transfer_bytes):
        if not weights or len(weights)>len(self.devices):raise ValueError('one row shard per admitted device required')
        torch=self.torch;pieces=[]
        with torch.inference_mode():
            for i,w in enumerate(weights):
                if w.ndim!=2 or tensor.ndim<1 or w.shape[1]!=tensor.shape[-1] or w.device!=self.devices[i] or w.dtype!=tensor.dtype:
                    raise ValueError('compatible explicitly placed row weight shards required')
                local=self.transfer(tensor,self.devices[i],max_bytes=max_transfer_bytes)
                piece=local@w.transpose(0,1)
                if not bool(torch.isfinite(piece).all()):raise ValueError('nonfinite shard result')
                pieces.append(self.transfer(piece,self.devices[0],max_bytes=max_transfer_bytes))
                self.events.append({'kind':'linear_output_shard','partition':i,'rows':w.shape[0]})
                self.check()
        return torch.cat(pieces,dim=-1),self.report()

    def report(self):
        return {'scope':'CPU_REFERENCE' if self.cpu else 'ATTENDED_GPU_EXECUTION','events':self.events.copy(),
                'transport':'explicit blocking host-staged copies','asynchronous':'NOT_RUN','rccl':'NOT_RUN',
                'hardware_certification':'NOT_RUN','cpu_fallback':False,'unified_memory':False}
