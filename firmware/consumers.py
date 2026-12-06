"""Bind existing decoded ROM fields to pinned Linux consumers without mutation."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from .parser import analyze_rom
from .csource import functions
from .smu_commands import generate,COMMIT,BASE


def references(directory):
    inventory=generate(directory);sources={};rows={r['file']:r for r in inventory['source_manifest']['files']}
    for file,row in rows.items():sources[file]=(Path(directory)/file).read_text()
    def ref(file,name,contains=()):
        text=sources[file];definition=next((r for r in functions(text) if r['name']==name),None)
        if not definition:raise ValueError('pinned consumer function not found: '+name)
        body=text[definition['start']:definition['end']]
        if any(token not in body for token in contains):raise ValueError('consumer evidence token missing: '+name)
        return {'function':name,'url':BASE+rows[file]['path']+f"#L{definition['line']}-L{definition['last_line']}",
                'file_sha256':rows[file]['sha256'],'line':definition['line'],'last_line':definition['last_line'],
                'function_text_sha256':sha256(body.encode()).hexdigest()}
    return inventory,sources,ref


def analyze(raw,directory):
    if not isinstance(raw,bytes):raise ValueError('immutable ROM bytes required')
    rom=analyze_rom(raw);inventory,sources,ref=references(directory);output=[]
    tables={t['name']:t for t in (rom.get('atom') or {}).get('data_tables',[])}
    pp=tables.get('powerplayinfo');profile=tables.get('asic_profiling_info');fw=tables.get('firmwareinfo')
    def field(owner,revision,name,record,consumers,interpretation,unit=None,derived=None):
        offset=record['offset'];size=record['size'];original=record['value']
        if type(original) is not int or int.from_bytes(raw[offset:offset+size],'little')!=original:raise ValueError('field value differs from source bytes')
        output.append({'path':owner+'/'+name,'offset':offset,'size':size,'endianness':'little','data_type':record['data_type'],
                       'structure_revision':revision,'original_value':original,'original_bytes':raw[offset:offset+size].hex(),
                       'unit':unit or record.get('unit'),'candidate_interpretation':interpretation,'supporting_header':record['source_reference'],
                       'driver_consumers':consumers,'confidence':'SOURCE_SUPPORTED','raw_byte_observation':'CONFIRMED',
                       'derived_driver_value':derived,'hardware_validation_required':True,'safe_operating_limit':'UNKNOWN'})
    if pp and pp['revision']==[8,1]:
        tune=next((c for c in pp['children'] if c['name']=='power_tune'),None)
        if tune:
            rev=tune['fields']['revision']['value']
            if rev not in (5,6,7):raise ValueError('unsupported PowerTune consumer revision')
            for name,cname,target,unit in [('socket_power_limit','usMaximumPowerDeliveryLimit','SocketPowerLimit','W'),
                                           ('tdc_limit','usTDC','TdcLimit','A'),('edc_limit','usEDCLimit','EdcLimit','A')]:
                if name not in tune['fields']:continue
                consumers=[ref('vega10_processpptables.c','get_tdp_table',(cname,)),
                           ref('vega10_powertune.c','vega10_initialize_power_tune_defaults',(target,cname))]
                text='Firmware field enters the driver table and the SMU PPTable request; physical electrical enforcement remains unmeasured'
                if name=='socket_power_limit':
                    consumers.extend([ref('vega10_powertune.c','vega10_enable_power_containment',('default_power_limit',)),
                                      ref('vega10_powertune.c','vega10_set_power_limit',('PPSMC_MSG_SetPptLimit','enable_pkg_pwr_tracking_feature'))])
                    text='Driver seeds default/current package power policy and conditionally sends SetPptLimit; not measured total board power'
                field('powerplayinfo/power_tune',[8,1,rev],name,tune['fields'][name],consumers,text,unit)
        for domain,consumer in [('gfxclk','vega10_populate_single_gfx_level'),('mclk','vega10_populate_single_memory_level'),('socclk','vega10_populate_single_soc_level')]:
            table=next((c for c in pp['children'] if c['name']==domain),None)
            if not table:continue
            for entry in table['children']:
                if 'clock' not in entry['fields']:continue
                original=entry['fields']['clock']['value']
                field(f'powerplayinfo/{domain}/{entry["name"]}',[8,1,table['fields']['revision']['value']],
                      'clock',entry['fields']['clock'],[ref('vega10_hwmgr.c',consumer)],
                      'Clock dependency input to the driver-generated SMU state table; index requests do not carry this frequency directly',
                      '10kHz',{'frequency_MHz':original/100,'physical_applied_frequency':'UNKNOWN'})
    if profile and profile['revision']==[4,1]:
        for name,member in [('minvddc','ulMinVddc'),('maxvddc','ulMaxVddc')]:
            record=profile['fields'][name];mv=record['value'];derived=None
            if 0<=mv<=1550:
                derived={'VID_driver_integer_conversion':((6200-mv*4)//25)&255,
                         'formula':'uint8((6200 - millivolts*4)/25); integer truncation',
                         'purpose':'source-defined encoding only, not an approved tuning target'}
            field('asic_profiling_info',[4,1],name,record,[
                ref('ppatomfwctrl.c','pp_atomfwctrl_get_avfs_information',(member,name)),
                ref('vega10_hwmgr.c','vega10_odn_initial_default_setting',(member,)),
                ref('vega10_hwmgr.c','vega10_populate_avfs_parameters',(member,'convert_to_vid')),
                ref('smu_helper.c','convert_to_vid',('6200','VOLTAGE_SCALE'))],
                'Seeds driver OverDrive voltage bounds and AVFS VID requests; VID numeric order is inverse to voltage',
                'mV (driver input convention)',derived)
    if fw and fw['revision']==[3,1]:
        for name,member in [('boot_vddc','usVddc'),('boot_vddci','usVddci'),('boot_mvddc','usMvddc')]:
            if name not in fw['fields']:continue
            consumers=[ref('ppatomfwctrl.c','pp_atomfwctrl_copy_vbios_bootup_values_3_1',(member,)),
                       ref('vega10_hwmgr.c','vega10_init_smc_table',(member,))]
            text='Boot rail request copied from firmware information; not a measured voltage or independent user tuning interface'
            derived=None
            if name=='boot_vddc':
                text+='; nonzero value scales by4 into SetFloorSocVoltage and locks boot SoC voltage until released'
                derived={'SetFloorSocVoltage_argument':fw['fields'][name]['value']*4}
            field('firmwareinfo',[3,1],name,fw['fields'][name],consumers,text,'mV',derived)
    smc=tables.get('smc_dpm_info')
    searched=('vega10_hwmgr.c','vega10_powertune.c','vega10_processpptables.c','vega10_smumgr.c')
    return {'schema':1,'status':'PASS','scope':'OFFLINE_ROM_AND_PINNED_DRIVER_CORRELATION','rom_sha256':rom['sha256'],
            'kernel_commit':COMMIT,'fields':output,'physical_execution':'NOT_RUN','mutation_authority':False,
            'smc_dpm':{'present':smc is not None,'revision':smc['revision'] if smc else None,
                'offset':smc['offset'] if smc else None,'consumer_status':'UNKNOWN',
                'bounded_search':list(searched),
                'direct_symbol_occurrences':{name:sum(sources[name].count(term) for term in ('smc_dpm_info','pp_atomfwctrl_get_smc_dpm_information')) for name in searched},
                'other_generation_helper':ref('ppatomfwctrl.c','pp_atomfwctrl_get_smc_dpm_information',('atom_smc_dpm_info_v4_1',)),
                'limitation':'The separate helper casts revision4.1 data and is not evidence that Vega10 consumes the ROM3.1 table. No full-firmware absence claim.'},
            'unknowns':['SMU admission and actual applied operating points','Physical current/power/voltage limits',
                        'UMC PHY selector destination and bit15 semantics','Board wiring and display link behavior'],
            'source_manifest_sha256':sha256(json.dumps(inventory['source_manifest'],sort_keys=True).encode()).hexdigest()}


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('rom',type=Path);p.add_argument('--sources',type=Path,required=True)
    a=p.parse_args()
    try:
        if a.rom.is_symlink() or not a.rom.is_file() or not 512<=a.rom.stat().st_size<=2*1024**2:raise ValueError('bounded regular ROM input required')
        print(json.dumps(analyze(a.rom.read_bytes(),a.sources),indent=2,allow_nan=False))
    except (OSError,ValueError,KeyError,TypeError) as e:p.exit(2,f'Firmware consumer correlation: {e}\n')


if __name__=='__main__':main()
