"""Per-device persistent weights and peak scratch budgets, never pooled VRAM."""
from control.access import accessible

FIELDS=('weights_bytes','activation_bytes','workspace_bytes','kv_bytes','communication_bytes')


def plan(devices, components, *, host_free_bytes, host_staging_bytes, reserve_bytes=1024**3, overhead_bytes=512*1024**2, electrical_budget=None):
    if any(type(x) is not int or x<0 for x in (host_free_bytes,host_staging_bytes,reserve_bytes,overhead_bytes)):
        raise ValueError('nonnegative integer memory budgets required')
    if not isinstance(devices,list) or not 1<=len(devices)<=4 or len({d['identity']['bdf'] for d in devices})!=len(devices):
        raise ValueError('one to four unique PCI devices required')
    fingerprints=[d.get('fingerprint') for d in devices if d.get('fingerprint')]
    if len(fingerprints)!=len(set(fingerprints)):raise ValueError('duplicate physical GPU identity')
    if not isinstance(components,list) or not 1<=len(components)<=128:raise ValueError('bounded component sequence required')
    names=set()
    for c in components:
        if not isinstance(c,dict) or set(c)!={'name',*FIELDS} or not isinstance(c['name'],str) or not c['name'] or c['name'] in names:
            raise ValueError('unique named components with explicit memory fields required')
        if any(type(c[k]) is not int or c[k]<0 for k in FIELDS):raise ValueError('nonnegative memory sizes required')
        names.add(c['name'])
    result={'status':'BLOCKED','evidence':'MEMORY_ESTIMATE','gpu_execution':'NOT_RUN','unified_memory':False,
            'host_staging_bytes':host_staging_bytes,'devices':[],'assignments':[],'transfers':[]}
    if electrical_budget is not None:
        from control.electrical import ElectricalBudget
        result['electrical']=ElectricalBudget(electrical_budget).assess(devices)
        if result['electrical']['status']!='PASS':return {**result,'reason':result['electrical']['reason']}
    if host_staging_bytes>host_free_bytes:return {**result,'reason':'host staging exceeds available RAM'}
    pool=[]
    for d in devices:
        free=d.get('free_vram_bytes',d.get('free_bytes'))
        if not d.get('fingerprint') or not accessible(d,hip=True) or type(free) is not int or free<=0:continue
        bdf=d['identity']['bdf'];width=d.get('link_width')
        if width not in (4,8,16):continue
        pool.append({'bdf':bdf,'free_bytes':free,'link_width':width,'numa_node':d.get('numa_node'),
                     'weights_bytes':0,'kv_bytes':0,'activation_bytes':0,'workspace_bytes':0,'communication_bytes':0,
                     'runtime_overhead_bytes':overhead_bytes,'reserve_bytes':reserve_bytes})
    previous=None
    for c in components:
        fits=[]
        for d in pool:
            proposed={**d,'weights_bytes':d['weights_bytes']+c['weights_bytes'],'kv_bytes':d['kv_bytes']+c['kv_bytes']}
            for k in ('activation_bytes','workspace_bytes','communication_bytes'):proposed[k]=max(d[k],c[k])
            proposed['required_bytes']=sum(proposed[k] for k in (*FIELDS,'runtime_overhead_bytes','reserve_bytes'))
            if proposed['required_bytes']<=d['free_bytes']:
                fits.append((d['bdf']==previous,d['link_width'],d['free_bytes']-proposed['required_bytes'],d['bdf'],proposed))
        if not fits:return {**result,'devices':pool,'reason':'component cannot fit on an accessible individual GPU: '+c['name']}
        chosen=max(fits,key=lambda x:x[:4])[-1]
        pool=[chosen if d['bdf']==chosen['bdf'] else d for d in pool]
        if previous is not None and previous!=chosen['bdf']:
            if not host_staging_bytes or c['activation_bytes']>host_staging_bytes:
                return {**result,'devices':pool,'reason':'host-staged boundary exceeds reserved host buffer'}
            result['transfers'].append({'from':previous,'to':chosen['bdf'],'before':c['name'],
                                        'estimated_bytes':c['activation_bytes'],'path':'host-staged','p2p':'NOT_RUN'})
        result['assignments'].append({'component':c['name'],'bdf':chosen['bdf']});previous=chosen['bdf']
    return {**result,'devices':pool,'status':'PASS','algorithm':'ordered greedy, conservative persistent weights; may reject a feasible alternative layout',
            'memory_measurement':'NOT_RUN','execution_admission':'separate live Stock, thermal and runtime gates required'}
