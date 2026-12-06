"""Read-only integrity intersections and a hash-bound ATOM UMC write-path trace.

Checksum coverage is separate from authentication. Symbolic writes below are
descriptions of the retained command, never register access or emulation of SMU.
"""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from .parser import analyze_rom

COMMAND12='a81581ee4a0e6d17d1801a64942bc29419566060eec4acb2140004ec55c2834c'
LINUX='https://github.com/torvalds/linux/blob/adc218676eef25575469234709c2d87185ca223a/drivers/gpu/drm/amd/'


def span(offset,size,total):
    if type(offset) is not int or type(size) is not int or offset<0 or size<=0 or offset>total or size>total-offset:
        raise ValueError('positive bounded integer byte range required')
    return offset,offset+size


def coverage(report,offset,size):
    start,end=span(offset,size,report['size'])
    checks=[];payloads=[]
    for image in report['pci_images']:
        check=image.get('checksum')
        if check and start<check['offset']+check['size'] and check['offset']<end:
            checks.append({'kind':'LEGACY_SUM8','offset':check['offset'],'size':check['size'],'valid':check['valid']})
    psp=report.get('psp')
    if psp:
        c=psp['checksum']
        if start<c['offset']+c['size'] and c['offset']<end:
            checks.append({'kind':'PSP_DIRECTORY_FLETCHER32','offset':c['offset'],'size':c['size'],'valid':c['valid']})
        for item in psp['payloads']:
            p=item.get('payload')
            if p and p['size'] and start<p['offset']+p['size'] and p['offset']<end:
                payloads.append({'entry_index':item['index'],'entry_type':item['entry_type'],'offset':p['offset'],'size':p['size'],
                    'location_status':item['location_status'],'ps1_header_fields':{k:v for k,v in p['fields'].items()},
                    'authentication_coverage':'UNKNOWN','signature_verified':False})
    return {'offset':offset,'size':size,'checksum_intersections':checks,'psp_payload_intersections':payloads,
            'cryptographic_coverage':'UNKNOWN','mutation_authorized':False,
            'limitation':'No intersection is not evidence of absent authentication. PSP entries may alias the legacy ROM. Raw PS1 lengths do not establish authenticated byte ranges.'}


def integrity(raw,query=None):
    if not isinstance(raw,bytes):raise ValueError('immutable ROM bytes required')
    report=analyze_rom(raw)
    # Keep the parser unchanged; range admission uses the actual input extent.
    report={**report,'size':len(raw)}
    rows=[]
    for kind in ('data_tables','command_tables'):
        for table in (report.get('atom') or {}).get(kind,[]):
            rows.append({'kind':kind,'name':table['name'],'revision':table['revision'],'sha256':table['sha256'],
                         **coverage(report,table['offset'],table['size'])})
    return {'schema':1,'status':'PASS','scope':'OFFLINE_INTEGRITY_INTERSECTIONS','rom_sha256':report['sha256'],
            'size':len(raw),'tables':rows,'query':coverage(report,*query) if query else None,
            'physical_execution':'NOT_RUN','signature_verification':'UNKNOWN','hardware_write_authority':False}


def umc_trace(raw):
    if not isinstance(raw,bytes):raise ValueError('immutable ROM bytes required')
    r=analyze_rom(raw);atom=r.get('atom') or {}
    command=next((x for x in atom.get('command_tables',[]) if x['index']==0x12),None)
    if not command or command['revision']!=[1,1] or command['sha256']!=COMMAND12:
        raise ValueError('UMC trace requires the independently disassembled command12 revision1.1 body')
    table=next((x for x in atom.get('data_tables',[]) if x['name']=='vram_info'),None)
    if not table or table['revision']!=[2,3]:raise ValueError('VRAM_Info2.3 required')
    phy=next((x for x in table['children'] if x['name']=='mc_phyinit'),None)
    if not phy:raise ValueError('MC PHY initializer missing')
    count=phy['fields']['umc_register_count']['value']
    desc=[x['fields']['encoded_register'] for x in phy['children'] if x['name'].startswith('register[')]
    if len(desc)!=count:raise ValueError('descriptor count differs')
    rows=[]
    for block in [x for x in phy['children'] if x['name'].startswith('settings_candidate[')]:
        for index,field in enumerate(desc):
            value=block['fields'][f'register_value[{index}]'];encoded=field['value']
            if encoded&~0x0101ffff:raise ValueError('unreviewed descriptor bits')
            indirect=bool(encoded&0x01000000)
            if indirect:
                selector=encoded&0x00ffffff
                writes=[(0x15c88,selector),(0x15c89,value['value'])]
            else:
                register=encoded if encoded>=0x15c00 else encoded|0x400
                writes=[(register,value['value'])]
            # Conditional on inherited reg_block==0: atom_put_dst adds that
            # block before testing index0 and shifting the index value by2.
            # Command12 selects MMIO but does not establish the register block.
            bus=[{'atom_register':n,'value':v} for reg,val in writes for n,v in ((0,reg<<2),(1,val))]
            rows.append({'block':block['name'],'descriptor':field,'value':value,
                'command_offset':command['offset'],'command_relative_branch':0xb8 if indirect else 0x9b,
                'symbolic_mmio_dword_writes':[{'register_index':a,'value':b} for a,b in writes],
                'symbolic_atom_bus_writes':bus,'symbolic_bus_requires_reg_block':0,
                'actual_caller_reg_block':'UNKNOWN','selector':selector if indirect else None,
                'confidence':'SOURCE_SUPPORTED','physical_register_semantics':'UNKNOWN',
                'units':'raw bits; MMIO dword indexes; not a timing or voltage unit',
                'hardware_execution':'NOT_RUN','modification_eligible':False})
    return {'schema':1,'status':'PASS','scope':'HASH_BOUND_OFFLINE_ATOM_PATH','rom_sha256':r['sha256'],
        'command':{k:command[k] for k in ('index','offset','size','revision','sha256')},'rows':rows,
        'source_references':[LINUX+'amdgpu/atom.c#L454-L500',LINUX+'amdgpu/atom.c#L901-L919',
            LINUX+'amdgpu/amdgpu_atombios.c#L1755-L1787',
            LINUX+'amdgpu/atom.c#L628-L644',LINUX+'amdgpu/atom.c#L1287-L1306',
            'firmware/analysis/rea-wx9100/atombios/command-12-bea6.txt'],
        'conditions':['Matching command12 body, VRAM_Info2.3 and selected settings candidate',
            'Symbolic index/data bus writes require inherited reg_block==0; actual caller state is UNKNOWN',
            'The pinned top-level interpreter resets reg_block to0, but nested table calls inherit state and command12 does not reset it',
            'Logical conditional path only; no claim that this candidate runs on a physical card',
            'Selector0 bit15 meaning and board-specific consequences remain UNKNOWN'],
        'physical_execution':'NOT_RUN','hardware_write_authority':False}


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('action',choices=['integrity','umc-trace']);p.add_argument('rom',type=Path)
    p.add_argument('--offset',type=lambda s:int(s,0));p.add_argument('--size',type=lambda s:int(s,0));a=p.parse_args()
    try:
        if a.rom.is_symlink() or not a.rom.is_file() or not 512<=a.rom.stat().st_size<=2*1024**2:raise ValueError('bounded regular ROM required')
        if (a.offset is None)!=(a.size is None):raise ValueError('offset and size required together')
        if a.action=='umc-trace' and a.offset is not None:raise ValueError('ranges apply only to integrity')
        raw=a.rom.read_bytes();result=integrity(raw,(a.offset,a.size) if a.offset is not None else None) if a.action=='integrity' else umc_trace(raw)
        print(json.dumps(result,indent=2,allow_nan=False))
    except (OSError,ValueError,KeyError,TypeError) as error:p.exit(2,f'Offline firmware coverage: {error}\n')


if __name__=='__main__':main()
