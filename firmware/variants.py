"""Read-only three-ROM comparison, exhaustive trailer proof and research profiles.

Reuses the existing PCI/ATOM parser, structural comparison, PowerPlay decoder
and integrity mapper. No image construction, firmware execution or tuning.
"""
import argparse
from collections import Counter
from hashlib import sha256
from itertools import combinations
import json
from pathlib import Path

from control.electrical import preview
from control.sysfs import ControlError
from .smu_commands import bounded_read
from .coverage import integrity, umc_trace
from .display_routes import inspect as display_routes
from .gop_validate import inspect_pe
from .parser import RomError, analyze_rom
from .parser.__main__ import MAX_ROM_BYTES, byte_runs, catalog, comparison, extraction_plan, identity
from .powerplay_edit import inspect as powerplay

LABELS = ('wx', 'wx_padded', 'mi25')
QUARANTINED = {'f349ff60f39c98c62a6f89842bb9ca29231174b1a840f1af16811e89da831779':
    'HP D05103 OEM: different voltage-controller configuration and SMU payload; no D05133 board-specific electrical validation'}


def candidate_policy(source_sha256):
    reason=QUARANTINED.get(source_sha256)
    return {'status':'QUARANTINED' if reason else 'UNQUALIFIED',
            'flash_authorized':False,'production_qualified':False,
            'reason':reason or 'physical board qualification and separate authorization required',
            'permitted':'read-only analysis; retain original bytes'}

RESEARCH_WATTS = (100, 150, 170, 200, 230, 250, 300)
LIMITATIONS = [
    'References are not authenticated originals for any physical board.',
    'Complete byte comparison does not establish complete semantic decoding.',
    'Checksums are not cryptographic authentication; PSP/CRC trust coverage remains UNKNOWN.',
    'A uniform trailer is a byte-content observation, not proof that it can be written or discarded.',
    'Display routing, driver start, applied power/clocks and performance are NOT_RUN.',
    'Firmware-only performance attribution requires matching workload, offload, power, clocks and software.',
]


def digest(raw):
    return sha256(raw).hexdigest()


def byte_content(raw, offset=0):
    """Count every byte; never infer a trailer from samples or its filename."""
    if not isinstance(raw, bytes) or type(offset) is not int or not 0 <= offset <= len(raw):
        raise ValueError('immutable bytes and a bounded offset required')
    tail = raw[offset:]
    counts = Counter(tail)
    fill = next(iter(counts)) if len(counts) == 1 else None
    return {'offset': offset, 'size': len(tail), 'checked_bytes': len(tail),
            'sha256': digest(tail), 'histogram': {f'0x{k:02x}': v for k,v in sorted(counts.items())},
            'uniform_byte': fill, 'zero_or_ff_uniform': bool(tail) and fill in (0,255),
            'method': 'exhaustive full-range byte count; no sampling'}


def extension(base, candidate):
    if not isinstance(base, bytes) or not isinstance(candidate, bytes) or not base or not candidate:
        raise ValueError('nonempty immutable source byte sequences required')
    runs = byte_runs(base,candidate)
    common = min(len(base),len(candidate))
    changed = sum(r['size'] for r in runs if r['status'] == 'modified')
    prefix_equal = len(candidate) >= len(base) and base == candidate[:len(base)]
    suffix = byte_content(candidate,len(base)) if len(candidate) > len(base) else None
    if len(candidate) < len(base):kind = 'TRUNCATED_CANDIDATE'
    elif len(candidate) == len(base):kind = 'IDENTICAL_FILE' if prefix_equal else 'MODIFIED_SAME_LENGTH'
    elif prefix_equal and suffix['zero_or_ff_uniform']:kind = 'IDENTICAL_PREFIX_WITH_UNIFORM_TRAILER'
    elif suffix['zero_or_ff_uniform']:kind = 'MODIFIED_PREFIX_WITH_UNIFORM_TRAILER'
    else:kind = 'EXTENDED_NONUNIFORM_CONTENT'
    return {'classification': kind, 'base_sha256': digest(base), 'candidate_sha256': digest(candidate),
            'common_bytes_compared': common, 'common_identical_bytes': common-changed,
            'common_modified_bytes': changed, 'candidate_prefix_sha256': digest(candidate[:common]),
            'base_prefix_sha256': digest(base[:common]), 'entire_base_is_identical_prefix': prefix_equal,
            'padding_only_equivalence_proven': bool(prefix_equal and suffix and suffix['zero_or_ff_uniform']),
            'candidate_extension': suffix, 'byte_runs': runs,
            'mutation_authorized': False}


def power_profiles(host_reserve_watts=None,host_budget_watts=None):
    if (host_reserve_watts is None) != (host_budget_watts is None):
        raise ValueError('host reserve and DC budget must be supplied together')
    rows=[]
    for watts in RESEARCH_WATTS:
        row={'per_card_watts': watts, 'three_card_gpu_budget_watts': 3*watts,
             'status': 'UNAPPROVED_RESEARCH_TARGET', 'monitoring_threshold': None,
             'applied_power_limit': None, 'measured_board_or_host_watts': None,
             'safe_operating_envelope': 'UNKNOWN', 'runtime_write_authority': False}
        if host_reserve_watts is not None:
            row['electrical_preview']=preview([watts]*3,host_reserve_watts,host_budget_watts)
        rows.append(row)
    return {'schema': 1, 'profiles': rows, 'phase10_profile_contract_changed': False,
            'scope': 'research metadata and optional existing electrical-preview arithmetic'}


def field_values(region):
    return {name:{k:f[k] for k in ('offset','size','data_type','value','unit','source_reference','confidence')}
            for name,f in region.get('fields',{}).items()}


def flatten(region,prefix=''):
    out={prefix+name:value for name,value in field_values(region).items()}
    for child in region.get('children',[]):out.update(flatten(child,prefix+child['name']+'/'))
    return out


def semantic_changes(before,after):
    old,new=catalog(before),catalog(after);rows=[];compared=0
    for name in sorted(old.keys() | new.keys()):
        left=flatten(old[name]) if name in old else {}
        right=flatten(new[name]) if name in new else {}
        for field in sorted(left.keys() | right.keys()):
            a,b=left.get(field),right.get(field)
            if a is not None and b is not None:
                compared+=1
                if all(a[k]==b[k] for k in ('value','data_type','unit')):continue
            rows.append({'region':name,'field':field,'left':a,'right':b,
                         'scope':'decoded field value/type/unit; offsets retain each original location'})
    return {'compared_common_fields':compared,'changed_or_one_sided_fields':len(rows),'changes':rows,
            'limitation':'Catalog regions overlap; counts are decoder observations, not unique changed-byte counts.'}


def artifact(raw,*,decompress_efi=False):
    report=analyze_rom(raw)
    atom=report.get('atom') or {}
    data={table['name']:table for table in atom.get('data_tables',[])}
    summary={'size':len(raw),'sha256':report['sha256'],'identity':identity(report),
             'identification_strings':{k:v['value'] for k,v in atom.get('identification_strings',{}).items()},
             'pci_images':[{k:img[k] for k in ('offset','size','sha256','code_type','last_image','checksum','efi_payload') if k in img}
                           for img in report['pci_images']],
             'atom_data_tables':len(atom.get('data_tables',[])),'atom_command_tables':len(atom.get('command_tables',[])),
             'psp_entries':len((report.get('psp') or {}).get('payloads',[])),
             'firmware_info_fields':field_values(data.get('firmwareinfo',{})),
             'beyond_pci_chain':byte_content(raw,sum(img['size'] for img in report['pci_images'])),
             'firmware_execution':'NOT_RUN','hardware_write_authority':False,
             'candidate_policy':candidate_policy(report['sha256'])}
    try:
        pp=powerplay(raw)
        summary['powerplay']={'offset':pp['offset'],'length':pp['length'],'decoded_field_count':len(pp['fields']),
            'hardware_operating_limits':pp['hardware_operating_limits'],
            'fields':{name:{k:f[k] for k in ('offset','length','raw_value','interpreted_value','unit','driver_reference')}
                      for name,f in pp['fields'].items() if name in (
                          'power_tune/socket_power_limit','power_tune/battery_power_limit','power_tune/small_power_limit',
                          'fan/fan_parameters','fan/target_temperature','thermal_controller/fan_parameters',
                          'power_control_limit','max_od_engine_clock','max_od_memory_clock','platform_caps','fan/revision') or
                          (name.startswith(('gfxclk/entry[','mclk/entry[','dcefclk/entry[')) and name.endswith('/clock'))}}
    except RomError as exc:summary['powerplay']={'status':'UNSUPPORTED','reason':str(exc)}
    try:
        summary['display']=display_routes(report)
        summary['display']['gate_scope']=(
            'ordinary_wx_gop_mask_gate describes the earlier WX GOP reference only; '
            'it is not an admission result for this image or another GOP revision')
    except RomError as exc:summary['display']={'status':'UNSUPPORTED','reason':str(exc)}
    summary['efi']=[]
    for index,img in enumerate(report['pci_images']):
        if img['code_type']!=3:continue
        payload=img['efi_payload'];start=payload['offset'];size=payload['size']
        item={'image_index':index,'compressed_payload_offset':start,'compressed_payload_bytes':size,
              'compressed_payload_sha256':digest(raw[start:start+size]),'decompression':'NOT_RUN'}
        if decompress_efi:
            selected={**report,'pci_images':[img],'psp':None}
            pe=extraction_plan(raw,selected,True)['pci-0-uefi.efi']
            item.update(decompression='PASS',decompressed_bytes=len(pe),pe=inspect_pe(pe))
        summary['efi'].append(item)
    return report,summary


def compare_three(roms,*,decompress_efi=False):
    if not isinstance(roms,dict) or set(roms)!=set(LABELS) or any(not isinstance(raw,bytes) for raw in roms.values()):
        raise ValueError('three explicitly named immutable wx, wx_padded and mi25 inputs required')
    parsed={};summaries={};reports={}
    for name in LABELS:
        parsed[name],summaries[name]=artifact(roms[name],decompress_efi=decompress_efi)
        reports[name+'-parsed.json']=parsed[name]
        reports[name+'-integrity.json']=integrity(roms[name])
        try:
            trace=umc_trace(roms[name])
            summaries[name]['umc_selector0']=[{'offset':row['value']['offset'],'value':row['value']['value'],
                'command_sha256':trace['command']['sha256'],'physical_register_semantics':'UNKNOWN'}
                for row in trace['rows'] if row['selector']==0]
        except ValueError as exc:trace={'status':'UNSUPPORTED','reason':str(exc),'physical_execution':'NOT_RUN'}
        reports[name+'-umc-trace.json']=trace
    pairs={}
    for left,right in combinations(LABELS,2):
        name=left+'-vs-'+right
        byte_report=comparison(roms[left],parsed[left],roms[right],parsed[right])
        # Keep exact ranges and decoded fields, without copying raw ROM chunks
        # into the report or creating a reconstruction/transplant artifact.
        def clean(value):
            if isinstance(value,dict):return {k:clean(v) for k,v in value.items() if k not in ('left_hex','right_hex')}
            if isinstance(value,list):return [clean(v) for v in value]
            return value
        reports[name+'-comparison.json']=clean(byte_report)
        semantic=semantic_changes(parsed[left],parsed[right])
        reports[name+'-semantic.json']=semantic
        runs=byte_report['by_file_offset']
        pairs[name]={'left_sha256':parsed[left]['sha256'],'right_sha256':parsed[right]['sha256'],
                     'byte_counts':dict(Counter({status:sum(r['size'] for r in runs if r['status']==status)
                                                for status in ('identical','modified','left_only','right_only')})),
                     'section_status_counts':dict(Counter(r['status'] for r in byte_report['sections'])),
                     'semantic_changed_or_one_sided_fields':semantic['changed_or_one_sided_fields']}
    ext=extension(roms['wx'],roms['wx_padded'])
    reports['wx-extension.json']=ext
    reports['summary.json']={'schema':1,'status':'OFFLINE_COMPARISON_COMPLETE','artifacts':summaries,'pairs':pairs,
            'wx_extension':{k:v for k,v in ext.items() if k!='byte_runs'},'research_power_profiles':power_profiles(),
            'limitations':LIMITATIONS,'physical_execution':'NOT_RUN','flashable':False,'hardware_write_authority':False}
    return reports


def read_input(path):
    raw=bounded_read(path,MAX_ROM_BYTES)
    if not raw:raise ValueError('nonempty ROM input required')
    return raw


def write_reports(output,reports):
    output=output.absolute()
    root=Path(__file__).resolve().parents[1]
    if output==root or output.is_relative_to(root) or any(p.is_symlink() for p in (output,*output.parents)):
        raise ValueError('new external report directory without symlink traversal required')
    output.mkdir(mode=0o700)
    hashes={}
    for name,value in reports.items():
        path=output/name
        with path.open('x') as handle:json.dump(value,handle,indent=2,allow_nan=False);handle.write('\n')
        hashes[name]=digest(path.read_bytes())
    return hashes


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    sub=parser.add_subparsers(dest='action',required=True)
    p=sub.add_parser('compare')
    for name in LABELS:p.add_argument('--'+name.replace('_','-'),type=Path,required=True)
    p.add_argument('--output',type=Path,required=True)
    p.add_argument('--decompress-efi',action='store_true',help='use existing optional uefi-firmware parser dependency')
    p=sub.add_parser('power-profiles')
    p.add_argument('--host-reserve-watts',type=int);p.add_argument('--host-budget-watts',type=int)
    args=parser.parse_args()
    try:
        if args.action=='power-profiles':result=power_profiles(args.host_reserve_watts,args.host_budget_watts)
        else:
            paths={name:getattr(args,name) for name in LABELS};roms={name:read_input(path) for name,path in paths.items()}
            reports=compare_three(roms,decompress_efi=args.decompress_efi)
            if any(digest(read_input(paths[name]))!=digest(raw) for name,raw in roms.items()):
                raise ValueError('source ROM changed during analysis')
            reports['inputs.json']={'schema':1,'inputs':{name:{'path':str(paths[name].absolute()),'bytes':len(raw),'sha256':digest(raw)}
                                                       for name,raw in roms.items()},'inputs_unchanged':True,'firmware_execution':'NOT_RUN'}
            result={'schema':1,'status':'OFFLINE_COMPARISON_COMPLETE','files':write_reports(args.output,reports),
                    'output':str(args.output.absolute()),'inputs_unchanged':True,'physical_execution':'NOT_RUN'}
        print(json.dumps(result,indent=2,allow_nan=False))
    except (ValueError,OSError,KeyError,ControlError) as exc:parser.exit(2,f'Firmware variants: {exc}\n')


if __name__=='__main__':main()
