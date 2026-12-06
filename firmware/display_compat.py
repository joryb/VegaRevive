"""Read-only DisplayObjectInfo dependency graphs and nonflashable table plans.

Reuses the ROM parser and display-route validator. No register, firmware or
sysfs writes are implemented here. A logical DisplayPort object does not name
the physical connector on a board.
"""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re

from .display_routes import inspect as inspect_routes
from .parser import RomError
from .parser.__main__ import read_rom
from .parser.layouts import LINUX, SOURCES
from .parser.rom import Region, common, decode_display

COMMIT = 'adc218676eef25575469234709c2d87185ca223a'
BIOS = LINUX + 'display/dc/bios/bios_parser2.c'
LINK = LINUX + 'display/dc/link/link_factory.c'
DDC = LINUX + 'display/dc/link/protocols/link_ddc.c'
KMS = LINUX + 'amdgpu/amdgpu_device.c'
OBJECT = f'https://github.com/torvalds/linux/blob/{COMMIT}/drivers/gpu/drm/radeon/ObjectID.h'
REA = 'firmware/analysis/phase3/rea-gop-followup.json'
DISPLAY_COMMANDS = {0:'asic_init',4:'digxencodercontrol',12:'setpixelclock',34:'blankcrtc',35:'enablecrtc',
                    41:'getsmuclockinfo',46:'setdceclock',54:'processi2cchanneltransaction',
                    76:'dig1transmittercontrol',78:'processauxchanneltransaction'}


def table(report, name, revision):
    region = next((t for t in (report.get('atom') or {}).get('data_tables', []) if t['name'] == name), None)
    if region is None or region.get('revision') != revision:
        raise RomError(f'{name} revision {revision} required')
    if (type(region.get('offset')) is not int or type(region.get('size')) is not int or
            not 0 <= region['offset'] < region['offset'] + region['size'] <= report['size']):
        raise RomError('table exceeds supplied ROM extent')
    return region


def field(region, name, revision, interpretation, consumers, *, sources=None):
    value = region['fields'][name]
    if (type(value.get('offset')) is not int or value.get('size') not in (1, 2, 4) or
            type(value.get('value')) is not int or not 0 <= value['value'] < 1 << (8*value['size']) or
            not region['offset'] <= value['offset'] < value['offset'] + value['size'] <= region['offset'] + region['size']):
        raise RomError('decoded field width, encoding or owner bounds invalid')
    return {'name': name, 'offset': value['offset'], 'width': value['size'], 'data_type': value['data_type'],
            'endianness': 'little', 'original_value': value['value'], 'structure_revision': revision,
            'candidate_interpretation': interpretation, 'sources': sources or [SOURCES['atom']],
            'consumers': consumers, 'confidence': 'SOURCE_SUPPORTED', 'observed_value': 'CONFIRMED',
            'hardware_validation_required': True, 'hardware_validation': 'NOT_RUN'}


def object_id(raw):
    if type(raw) is not int or not 0 <= raw <= 65535:raise RomError('uint16 object ID required')
    kind = (raw & 0x7000) >> 12
    ident = raw & 0xff
    return {'raw': raw, 'type': kind, 'type_domain': 'packed ATOM BIOS object type', 'instance': (raw & 0x0700) >> 8, 'id': ident,
            'reserved_bits': raw & 0x8800,
            'logical_type': 'DISPLAY_PORT' if kind == 3 and ident == 0x13 else 'OTHER_OR_UNKNOWN',
            'physical_connector': 'UNKNOWN', 'source': OBJECT + '#L154-L160'}


def gpio_assignments(report):
    gpio = table(report, 'gpio_pin_lut', [2, 1]);result = {}
    for row in gpio.get('children', []):
        if not row['name'].startswith('gpio['):continue
        fields = {name: field(row, name, [2, 1], description, ['get_gpio_i2c_info', 'bios_parser_get_gpio_pin_info'])
                  for name, description in [('data_a_reg_index', 'raw register index; pinned DC consumers apply le16_to_cpu to this declared uint32 field'),
                                            ('gpio_bitshift', 'GPIO data bit shift'), ('gpio_mask_bitshift', 'GPIO mask bit shift'),
                                            ('gpio_id', 'GPIO lookup ID, not a physical connector number')]}
        number = fields['gpio_id']['original_value']
        if number in result:raise RomError('duplicate GPIO assignment makes routing ambiguous')
        result[number] = {'offset': row['offset'], 'fields': fields,
                          'values': {name: value['original_value'] for name, value in fields.items()},
                          'consumer_register_index_low16': fields['data_a_reg_index']['original_value'] & 0xffff}
    return gpio, result


def command_inventory(report):
    atom=report.get('atom') or {};directory=atom.get('command_directory')
    if directory is None:return []
    revision=[directory['fields'][key]['value'] for key in ('format_revision','content_revision')]
    if revision!=[2,1]:raise RomError('display command aliases require master-command revision2.1')
    output=[]
    for index,name in sorted(DISPLAY_COMMANDS.items()):
        pointer_name=f'table_pointer[{index}]'
        if pointer_name not in directory['fields']:continue
        pointer=field(directory,pointer_name,[2,1],f'ATOM master-command pointer for {name}; not an SMU mailbox message ID',
                      ['ATOM command interpreter indexed dispatch'],sources=[SOURCES['atom']+'#L271-L352',LINUX+'display/dc/bios/command_table2.c'])
        target=next((t for t in atom.get('command_tables',[]) if t['index']==index),None)
        if (target is None and pointer['original_value']) or (target is not None and target['offset']!=pointer['original_value']):
            raise RomError('master command pointer and parsed command extent disagree')
        output.append({'namespace':'ATOM_MASTER_COMMAND_TABLE_v2_1','index':index,'name':name,'pointer':pointer,
                       'present':target is not None,'offset':target['offset'] if target else None,
                       'bytes':target['size'] if target else 0,'revision':target['revision'] if target else None,
                       'sha256':target['sha256'] if target else None,'hardware_execution':'NOT_RUN',
                       'external_table_and_register_dependencies':'UNKNOWN'})
    return output


def analyze(report):
    if not isinstance(report, dict) or not re.fullmatch('[a-f0-9]{64}', report.get('sha256', '')):
        raise RomError('digest-bound parsed ROM report required')
    routes = inspect_routes(report)
    display = table(report, 'displayobjectinfo', [1, 4]);gpio, pins = gpio_assignments(report)
    nodes = [{'id': 'table:display', 'kind': 'ATOM_TABLE', 'offset': display['offset'], 'bytes': display['size'], 'revision': [1, 4]},
             {'id': 'table:gpio', 'kind': 'ATOM_TABLE', 'offset': gpio['offset'], 'bytes': gpio['size'], 'revision': [2, 1]}]
    edges = [];paths = [];issues = [];decoded = [];commands=command_inventory(report)
    rows = [r for r in display['children'] if r['name'].startswith('path[')]
    mask = field(display, 'supported_devices', [1, 4], 'device-tag availability vector; zero is rejected by ordinary audited WX GOP initialization',
                 ['GOP FUN_000015c4'], sources=[SOURCES['atom'], REA+'#ev_2a7baed8b631e2be970f13e5f2514f2d70f2b135a0a2b5d50ae3e9df692e4108'])
    count = field(display, 'path_count', [1, 4], 'all paths, including generic nonconnector paths; Linux counts nonzero encoderobjid entries', ['bios_parser_get_connectors_number'], sources=[BIOS+'#L138-L159'])
    decoded += [mask, count]
    for command in commands:
        decoded.append(command['pointer'])
        if command['present']:
            identifier=f'command:{command["index"]}'
            nodes.append({'id':identifier,'kind':'ATOM_COMMAND_INTERFACE',**command})
            edges.append({'from':'table:display','to':identifier,'relation':'prepared_driver_command_dependency',
                          'confidence':'SOURCE_SUPPORTED','evidence':[SOURCES['atom'],LINUX+'display/dc/bios/command_table2.c'],
                          'execution_observed':False})
    for index, (row, route) in enumerate(zip(rows, routes['paths'])):
        if row['offset'] != display['offset']+8+16*index or row['size']!=16:raise RomError('display path record offset or stride differs from revision1.4')
        values = {name: entry['value'] for name, entry in row['fields'].items()}
        connector = object_id(values['display_object_id']);encoder = object_id(values['encoder_object_id'])
        node = f'path:{index}';nodes.append({'id': node, 'kind': 'DISPLAY_PATH', 'offset': row['offset'], 'connector': connector, 'encoder': encoder})
        edges.append({'from': node, 'to': 'table:display', 'relation': 'declared_by', 'confidence': 'CONFIRMED', 'evidence': [SOURCES['atom']+'#L1009-L1042']})
        if connector['reserved_bits'] or encoder['reserved_bits']:issues.append({'path': index, 'reason': 'reserved object-ID bits are set', 'confidence': 'UNKNOWN'})
        if values['encoder_object_id'] and connector['type']==3 and encoder['type']!=2:
            issues.append({'path': index, 'reason': 'connector references an object outside the encoder type', 'confidence': 'SOURCE_SUPPORTED'})
        for name in ('display_object_id', 'encoder_object_id', 'display_record_offset', 'encoder_record_offset', 'device_tag'):
            decoded.append(field(row, name, [1, 4], {'display_record_offset': 'relative to DisplayObjectInfo table, not ROM base',
                                                   'encoder_record_offset': 'relative to DisplayObjectInfo table, not ROM base',
                                                   'device_tag': 'logical supported-device bit vector'}.get(name, 'ATOM object ID with type, instance and ID fields'),
                                 ['bios_parser_get_connector_id', 'bios_parser_get_src_obj', 'bios_parser_get_i2c_info', 'bios_parser_get_hpd_info'], sources=[SOURCES['atom'], BIOS, OBJECT]))
        records = route['record_chains'].get('display_record_offset', {}).get('records', [])
        mappings = {};unknown_records = []
        for record in records:
            kind = record['fields']['record_type']['value']
            if kind not in (1, 2):
                unknown_records.append({'offset': record['offset'], 'record_type': kind, 'confidence': 'UNKNOWN'});continue
            role = 'ddc' if kind == 1 else 'hpd'
            if role in mappings:raise RomError('duplicate DDC or HPD records are ambiguous')
            original = record['fields']['i2c_id' if kind == 1 else 'pin_id']
            number = original['value'];pin = pins.get(number)
            if pin is None:issues.append({'path': index, 'reason': f'{role} GPIO lookup ID {number:#x} is missing', 'confidence': 'SOURCE_SUPPORTED'})
            record_owner = {'offset': record['offset'], 'size': record['fields']['record_size']['value'], 'fields': record['fields']}
            semantic = field(record_owner, 'i2c_id' if kind == 1 else 'pin_id', [1, 4],
                             'I2C capability/engine/lane encoding' if kind == 1 else 'HPD GPIO UID resolved through GPIO lookup table',
                             ['get_gpio_i2c_info' if kind == 1 else 'bios_parser_get_hpd_info'], sources=[BIOS, SOURCES['atom']])
            decoded.append(semantic)
            mapping = {'lookup_id': number, 'record_offset': original['offset'], 'gpio_assignment': pin,
                       'physical_wiring': 'UNKNOWN', 'confidence': 'SOURCE_SUPPORTED'}
            if kind == 1:
                mapping.update(hardware_assisted=bool(number & 0x80), engine_id=(number & 0x70) >> 4, lane_mux=number & 0x0f,
                               slave_address=record['fields']['i2c_slave_address']['value'],
                               aux_relationship='Linux passes decoded i2c_line through GPIO DDC selection and link encoder channel; physical AUX routing remains UNKNOWN')
            else:mapping['plugin_pin_state'] = record['fields']['plugin_pin_state']['value']
            mappings[role] = mapping
            identifier=f'{role}:{index}';nodes.append({'id': identifier, 'kind': 'LOGICAL_GPIO_DEPENDENCY', **mapping})
            edges.append({'from': node, 'to': identifier, 'relation': 'requires', 'confidence': 'SOURCE_SUPPORTED', 'evidence': [BIOS, DDC, LINK]})
            if pin:edges.append({'from': identifier, 'to': 'table:gpio', 'relation': 'resolves_lookup_id', 'confidence': 'SOURCE_SUPPORTED', 'evidence': [BIOS+'#L459-L520']})
        linux_candidate = values['encoder_object_id'] != 0
        if linux_candidate and connector['type'] == 3 and connector['id'] == 0x13:
            for role in ('ddc', 'hpd'):
                if role not in mappings:issues.append({'path': index, 'reason': f'DisplayPort path lacks decoded {role} record', 'confidence': 'SOURCE_SUPPORTED'})
        paths.append({'index': index, 'offset': row['offset'], 'object_id': connector, 'encoder': encoder, 'device_tag': values['device_tag'],
                      'linux_connector_candidate': linux_candidate, 'mappings': mappings, 'unknown_records': unknown_records,
                      'physical_connector': 'UNKNOWN'})
    for name, description in [('gop', 'audited ordinary WX GOP initialization requires nonzero display-device mask'),
                              ('asic', 'board-specific ASIC initialization and display-controller configuration'),
                              ('driver', 'Linux CONFIG_DRM_AMD_DC, amdgpu.dc and generic virtual-display/harvest-DMU admission; Windows initialization unknown'),
                              ('physical', 'actual Mini DisplayPort electrical routing, AUX/DDC/HPD and signal integrity'),
                              ('link', 'EDID communication, receiver capabilities and DisplayPort link training')]:
        contexts=['UEFI_POST'] if name=='gop' else ['UEFI_POST','LINUX_DRM_KMS','WINDOWS_DISPLAY']
        identifier='dependency:'+name;nodes.append({'id': identifier, 'kind': 'UNVALIDATED_DEPENDENCY', 'description': description, 'hardware_status': 'NOT_RUN','contexts':contexts})
        edges.append({'from': 'table:display', 'to': identifier, 'relation': 'requires_validation', 'contexts':contexts,
                      'confidence': 'HARDWARE_VALIDATION_REQUIRED', 'evidence': [REA, KMS, LINK]})
    return {'schema': 1, 'scope': 'OFFLINE_DISPLAY_DEPENDENCY_ANALYSIS', 'source_rom_sha256': report['sha256'],
            'status': 'FAIL' if issues else 'PASS', 'confidence': 'SOURCE_SUPPORTED', 'hardware_execution': 'NOT_RUN',
            'display_admission': 'BLOCKED' if issues or not mask['original_value'] or not any(p['linux_connector_candidate'] for p in paths) else 'HARDWARE_VALIDATION_REQUIRED',
            'physical_port_mapping': 'UNKNOWN', 'device_mask': mask['original_value'], 'path_count': count['original_value'],
            'linux_connector_candidate_count': sum(p['linux_connector_candidate'] for p in paths),
            'ordinary_wx_gop_mask_gate': routes['ordinary_wx_gop_mask_gate'], 'decoded_fields': decoded,
            'paths': paths, 'nodes': nodes, 'edges': edges, 'issues': issues,'command_interfaces':commands,
            'feature_branches':{'UEFI_POST':{'gop_dependency':True,'hardware_status':'NOT_RUN'},
                                'LINUX_DRM_KMS':{'gop_required_by_this_analysis':False,'driver_source':KMS,'hardware_status':'NOT_RUN'},
                                'WINDOWS_DISPLAY':{'gop_prerequisite':'UNKNOWN; not assumed','driver_initialization':'UNKNOWN','hardware_status':'NOT_RUN'}},
            'unknowns': ['Which declared path corresponds to the physical MI25 Mini DisplayPort', 'Board routing and display PHY behavior',
                         'GOP/Windows driver initialization on this physical board', 'SMU admission and hardware harvest state']}


def compare(base, donor):
    left=analyze(base);right=analyze(donor);_,pins=gpio_assignments(base);comparisons=[]
    for path in right['paths']:
        if not path['linux_connector_candidate']:continue
        matches={}
        for role,mapping in path['mappings'].items():
            candidate=pins.get(mapping['lookup_id']);original=mapping['gpio_assignment']
            matches[role]={'id': mapping['lookup_id'], 'base_offset': candidate['offset'] if candidate else None,
                           'donor_offset': original['offset'] if original else None,
                           'identical_declared_assignment': bool(candidate and original and candidate['values']==original['values']),
                           'physical_compatibility': 'UNKNOWN'}
        comparisons.append({'donor_path_index': path['index'], 'gpio_dependencies': matches})
    commands=[]
    for original in left['command_interfaces']:
        other=next((c for c in right['command_interfaces'] if c['index']==original['index']),None)
        commands.append({'index':original['index'],'name':original['name'],'base':original,'donor':other,
                         'byte_identical':bool(other and original['present'] and other['present'] and original['sha256']==other['sha256']),
                         'runtime_equivalence':'UNKNOWN; identical command bytes do not establish identical table/register state or hardware behavior'})
    return {'schema': 1, 'scope': 'OFFLINE_DISPLAY_COMPARISON', 'base': left, 'donor': right,
            'gpio_dependency_comparison': comparisons, 'hardware_compatibility': 'UNKNOWN', 'hardware_execution': 'NOT_RUN',
            'command_comparison':commands,
            'conclusion': 'Identical GPIO declarations can reduce candidate table dependencies; they do not establish board wiring or working display output.'}


def candidate(base_raw, base, donor_raw, donor, index, mode='single-path', expected_base_sha256=None):
    if sha256(base_raw).hexdigest()!=base['sha256'] or sha256(donor_raw).hexdigest()!=donor['sha256']:
        raise RomError('source ROM/report digest binding differs')
    if expected_base_sha256 is not None and expected_base_sha256!=base['sha256']:raise RomError('expected original ROM hash differs')
    def verify_bytes(raw,report):
        images=report.get('pci_images',[])
        if not images and report.get('scope')!='SYNTHETIC_CARRIER':raise RomError('Vega10 PCI identity or explicitly synthetic carrier required')
        for image in images:
            pcir=next((r for r in image.get('children',[]) if r.get('name')=='pcir'),{})
            fields=pcir.get('fields',{})
            if fields.get('vendor_id',{}).get('value')!=0x1002 or fields.get('device_id',{}).get('value') not in (0x6860,0x6861):
                raise RomError('source PCI identity outside MI25/WX9100 scope')
        for image in report.get('pci_images',[]):
            if image.get('code_type')==0 and not image.get('checksum',{}).get('valid'):raise RomError('source legacy ROM checksum failed')
        if report.get('psp') and not report['psp']['checksum']['valid']:raise RomError('source PSP directory checksum failed')
        def walk(region):
            for value in region.get('fields',{}).values():
                if type(value.get('value')) is int:
                    at,width=value['offset'],value['size']
                    if not 0<=at<at+width<=len(raw) or int.from_bytes(raw[at:at+width],'little')!=value['value']:
                        raise RomError('source report field does not match original bytes')
            for child in region.get('children',[]):walk(child)
        for image in images:walk(image)
        for name,rev in (('displayobjectinfo',[1,4]),('gpio_pin_lut',[2,1])):
            region=table(report,name,rev);walk(region)
            if list(raw[region['offset']+2:region['offset']+4])!=rev or int.from_bytes(raw[region['offset']:region['offset']+2],'little')!=region['size']:
                raise RomError('source table header differs from parsed revision or size')
    verify_bytes(base_raw,base);verify_bytes(donor_raw,donor)
    if mode not in ('mask-only','single-path') or type(index) is not int:raise RomError('known analysis mode and integer donor path required')
    comparison=compare(base,donor);graph=comparison['donor']
    if graph['status']!='PASS':raise RomError('donor display graph fails static dependency validation')
    if not 0<=index<len(graph['paths']) or not graph['paths'][index]['linux_connector_candidate']:raise RomError('selected donor path must have a logical encoder')
    selected=graph['paths'][index]
    if selected['object_id']['type']!=3 or selected['object_id']['logical_type']!='DISPLAY_PORT' or not selected['object_id']['instance'] or selected['encoder']['type']!=2:
        raise RomError('selected donor path is not a known DisplayPort connector and encoder')
    if selected['unknown_records'] or selected['object_id']['reserved_bits'] or selected['encoder']['reserved_bits']:
        raise RomError('unidentified selected-path data cannot become a proposed transplant')
    base_table=table(base,'displayobjectinfo',[1,4]);donor_table=table(donor,'displayobjectinfo',[1,4])
    mask=base_table['fields']['supported_devices'];original=base_raw[mask['offset']:mask['offset']+2];replacement=selected['device_tag'].to_bytes(2,'little')
    proposal={'field':'displayobjectinfo.supported_devices','offset':mask['offset'],'width':2,'endianness':'little',
              'original_bytes':original.hex(),'proposed_bytes':replacement.hex(),'original_value':int.from_bytes(original,'little'),
              'proposed_value':selected['device_tag'],'evidence':[SOURCES['atom'],REA],'confidence':'SOURCE_SUPPORTED',
              'application_scope':'FIELD_PREVIEW_ONLY; no validated placement or ROM mutation'}
    blockers=['Physical Mini DisplayPort wiring and electrical compatibility unknown','GOP transplantation/PCI image chain/integrity/trust dependencies unresolved',
              'Original physical-card SPI backup, board revision, recovery readiness and explicit generation authorization absent',
              'ASIC/display PHY initialization, Linux runtime and Windows initialization require independent validation']
    result={'schema':'vegarevive-display-research-plan-v1','scope':'NONFLASHABLE_OFFLINE_PLAN','status':'BLOCKED',
            'base_rom_sha256':base['sha256'],'donor_rom_sha256':donor['sha256'],'selected_donor_path':index,'mode':mode,
            'hardware_validation':'NOT_RUN','production_qualified':False,'image_generation':'DISABLED','proposed_fields':[proposal],
            'board_binding':'UNKNOWN; community/reference ROM identity does not identify a physical MI25 board',
            'blockers':blockers,'expected_effect':'Provide one logical DisplayPort declaration for investigation; working display output is not established',
            'rollback':{'source_rom_sha256':base['sha256'],'original_table_offset':base_table['offset'],
                        'original_table_bytes':base_raw[base_table['offset']:base_table['offset']+base_table['size']].hex(),
                        'instruction':'No ROM is generated or changed. Discard this plan; original source bytes remain untouched.'},
            'gpio_dependencies':next(p for p in comparison['gpio_dependency_comparison'] if p['donor_path_index']==index),
            'risks':['A logical path may target an unwired PHY or HPD/AUX pins','Table relocation can overlap protected or board-specific data','Full donor table substitution can describe nonexistent connectors']}
    if mode=='mask-only':
        if comparison['base']['linux_connector_candidate_count']==0:result['blockers'].append('Mask-only change leaves zero Linux connector candidates; it is insufficient')
        result['reverse_field']={**proposal,'original_bytes':replacement.hex(),'proposed_bytes':original.hex(),
                                 'original_value':selected['device_tag'],'proposed_value':int.from_bytes(original,'little')}
        return result
    row=next(p for p in donor_table['children'] if p['name']==f'path[{index}]')
    payload=bytearray(base_raw[base_table['offset']:base_table['offset']+8]);payload[4:6]=replacement;payload[6]=1
    path=bytearray(donor_raw[row['offset']:row['offset']+16]);records=bytearray();copied=[]
    for name,position in (('display_record_offset',2),('encoder_record_offset',8),('external_encoder_record_offset',10)):
        relative=row['fields'][name]['value']
        if not relative:path[position:position+2]=b'\x00\x00';continue
        chain=next(c for c in donor_table['children'] if c['name'].startswith('record_chain[') and c['offset']==donor_table['offset']+relative)
        if any(r['fields']['record_type']['value'] not in (1,2,20) for r in chain['children']):raise RomError('unknown selected record cannot become a proposed transplant')
        if 'end_marker' not in chain['fields']:raise RomError('terminated donor record chain required')
        end=chain['fields']['end_marker']['offset']+1
        raw=donor_raw[chain['offset']:end]
        path[position:position+2]=(24+len(records)).to_bytes(2,'little')
        copied.append({'role':name,'source_offset':chain['offset'],'source_bytes':raw.hex(),'payload_offset':24+len(records)})
        records.extend(raw)
    payload.extend(path);payload.extend(records);payload[0:2]=len(payload).to_bytes(2,'little')
    parsed=Region(bytes(payload),0,len(payload),'displayobjectinfo',SOURCES['atom']);revision=common(parsed);decode_display(parsed)
    checked=parsed.result();checked['revision']=list(revision)
    fixture={'size':len(payload),'sha256':sha256(payload).hexdigest(),'atom':{'data_tables':[checked]}}
    inspect_routes(fixture)
    result['table_payload']={'kind':'ANALYSIS_TABLE_ONLY','bytes':len(payload),'hex':payload.hex(),'sha256':sha256(payload).hexdigest(),
                             'round_trip_structure':'PASS','in_place_patch':False,'placement_offset':None,
                             'copied_record_chains':copied,'reserved_header_byte_preserved':payload[7]==base_raw[base_table['offset']+7]}
    transforms=[]
    for name,payload_at,width,source_at,source,owner in [
            ('table_size',0,2,base_table['offset'],base_raw,'BASE_ROM'),
            ('supported_devices',4,2,base_table['offset']+4,base_raw,'BASE_ROM'),
            ('path_count',6,1,base_table['offset']+6,base_raw,'BASE_ROM'),
            *[(name,8+position,2,row['fields'][name]['offset'],donor_raw,'DONOR_ROM')
              for name,position in (('display_record_offset',2),('encoder_record_offset',8),('external_encoder_record_offset',10))]]:
        before=source[source_at:source_at+width];after=bytes(payload[payload_at:payload_at+width])
        transforms.append({'field':name,'source_kind':owner,'source_offset':source_at,'payload_offset':payload_at,
                           'target_rom_offset':None,'width':width,'endianness':'little','structure_revision':[1,4],
                           'original_bytes':before.hex(),'proposed_bytes':after.hex(),
                           'original_value':int.from_bytes(before,'little'),'proposed_value':int.from_bytes(after,'little'),
                           'reason':'compact single-path table construction and table-relative record rebasing',
                           'confidence':'SOURCE_SUPPORTED','evidence':[SOURCES['atom'],BIOS],
                           'hardware_validation':'NOT_RUN'})
    result['table_payload']['field_transformations']=transforms
    result['table_payload']['opaque_byte_preservation']=[
        {'payload_offset':7,'source_kind':'BASE_ROM','source_offset':base_table['offset']+7,'original_bytes':bytes(payload[7:8]).hex(),'proposed_bytes':bytes(payload[7:8]).hex(),'semantics':'UNKNOWN','confidence':'UNKNOWN'},
        {'payload_offset':23,'source_kind':'DONOR_ROM','source_offset':row['offset']+15,'original_bytes':bytes(payload[23:24]).hex(),'proposed_bytes':bytes(payload[23:24]).hex(),'semantics':'UNKNOWN','confidence':'UNKNOWN'}]
    if len(payload)>base_table['size']:result['blockers'].append('Candidate exceeds original table allocation; no safe relocation or expansion site established')
    if not all(p['identical_declared_assignment'] for p in result['gpio_dependencies']['gpio_dependencies'].values()):
        result['blockers'].append('Selected GPIO dependencies differ or are missing in the base')
    return result


def main():
    p=argparse.ArgumentParser(description=__doc__);sub=p.add_subparsers(dest='action',required=True)
    sub.add_parser('inspect').add_argument('rom',type=Path)
    for name in ('compare','candidate'):
        cmd=sub.add_parser(name);cmd.add_argument('base',type=Path);cmd.add_argument('donor',type=Path)
        if name=='candidate':cmd.add_argument('--path-index',type=int,required=True);cmd.add_argument('--mode',choices=('single-path','mask-only'),default='single-path');cmd.add_argument('--expected-base-sha256')
    a=p.parse_args()
    try:
        if a.action=='inspect':result=analyze(read_rom(a.rom)[1])
        else:
            raw,base=read_rom(a.base);other,donor=read_rom(a.donor)
            result=compare(base,donor) if a.action=='compare' else candidate(raw,base,other,donor,a.path_index,a.mode,a.expected_base_sha256)
        print(json.dumps(result,indent=2,sort_keys=True))
    except (OSError,ValueError,KeyError,TypeError) as error:p.exit(2,f'Display compatibility: {error}\n')


if __name__=='__main__':main()
