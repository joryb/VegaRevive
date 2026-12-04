"""Scoped component-forward timing hooks, with explicit device provenance."""
from time import perf_counter


class Components:
    def __init__(self, modules, device, *, bdf=None):
        import torch
        self.torch=torch;self.device=torch.device(device);self.bdf=bdf;self.rows=[];self.handles=[];self.pending={}
        if not modules or len(modules)>32 or self.device.type not in ('cpu','cuda'):raise ValueError('bounded named Torch components and supported device required')
        if (self.device.type=='cuda')!=(bdf is not None):raise ValueError('physical timing requires an explicit bound BDF')
        if self.device.type=='cuda':
            from rocm.torch_probe import BDF
            if not isinstance(bdf,str) or not BDF.fullmatch(bdf):raise ValueError('canonical bound PCI identity required')
        try:
            for name,module in modules.items():
                if not isinstance(name,str) or not name or not isinstance(module,torch.nn.Module):raise ValueError('trusted named Torch modules required')
                if any(p.device!=self.device for p in list(module.parameters())+list(module.buffers())):raise ValueError('component parameters or buffers are on another device')
                self.handles.append(module.register_forward_pre_hook(self.before(name),with_kwargs=True))
                self.handles.append(module.register_forward_hook(self.after(name),with_kwargs=True,always_call=True))
        except Exception:self.close();raise

    def synchronize(self):
        if self.device.type=='cuda':self.torch.cuda.synchronize(self.device)

    def before(self,name):
        def hook(module,args,kwargs):
            self.synchronize();self.pending.setdefault(name,[]).append(perf_counter())
        return hook

    def after(self,name):
        def hook(module,args,kwargs,output):
            self.synchronize();start=self.pending[name].pop();elapsed=perf_counter()-start
            if elapsed<0:raise RuntimeError('invalid component clock')
            self.rows.append({'component':name,'status':'FAIL' if output is None else 'PASS','seconds':elapsed,
                              'device':str(self.device),'bdf':self.bdf,'scope':'CPU_COMPONENT_EXECUTION' if self.device.type=='cpu' else 'GPU_COMPONENT_EXECUTION',
                              'peak_vram_bytes':None if self.device.type=='cpu' else self.torch.cuda.max_memory_allocated(self.device),
                              'measurement':'inclusive module forward wall time, synchronized on the selected GPU',
                              'hardware_certification':'NOT_RUN'})
        return hook

    def close(self):
        for handle in self.handles:handle.remove()
        self.handles=[]

    def __enter__(self):return self
    def __exit__(self,*args):self.close()
