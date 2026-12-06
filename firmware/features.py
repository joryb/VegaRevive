"""Feature plans layered on the existing firmware composition/dependency solver.

This module describes dependencies, never constructs ROM bytes or authorizes
physical operations. Source-supported SMU IDs are not firmware acceptance proof.
"""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re

from .branches.__main__ import CATALOG
from .branches.composition import compose
from .parser import RomError,analyze_rom
from .parser.__main__ import read_rom
from .parser.layouts import FIXED,DATA_NAMES,LINUX
from .parser.rom import DECODERS
from .research import graph,sealed
from .smu_commands import load as smu_inventory

HWMGR=LINUX+'pm/powerplay/hwmgr/vega10_hwmgr.c'

FEATURES={
    'linux_compute':{
        'modules':['powerplay','pcie'],'structures':['firmwareinfo','smc_dpm_info','smu_info','gfx_info','vram_info','powerplayinfo'],
        'driver':['AMDGPU and KFD bind the physical PCI identity','native gfx900 runtime and kernel libraries','per-device DRM/KFD access'],
        'messages':['GetDriverIfVersion','EnableSmuFeatures','TransferTableDram2Smu'],
        'hardware':['original board initialization','HBM2 capacity and integrity','cooling and power delivery'],
        'modification_need':'UNKNOWN; qualify stock runtime before proposing a firmware change'},
    'windows_native':{
        'modules':['identity','powerplay'],'structures':['firmwareinfo','smc_dpm_info','powerplayinfo'],
        'driver':['signed native6860 revision/subsystem match','device resources and proprietary driver initialization','actual API numerical execution'],
        'messages':[],
        'hardware':['physical revision identity','Windows PCI resources','Linux regression'],
        'modification_need':'UNKNOWN; a signed INF match does not establish a firmware defect'},
    'uefi_gop':{
        'modules':['gop'],'structures':['displayobjectinfo','dce_info','firmwareinfo'],
        'driver':['PCI EFI image admission','GOP protocol and framebuffer initialization'],
        'messages':['RequestDisplayClockByFreq'],
        'hardware':['PCI ROM capacity','actual GOP execution','electrical connector routing if display output requested'],
        'modification_need':'UNKNOWN; donor GOP includes integrity, PCI-chain and display-mask dependencies'},
    'mini_displayport':{
        'modules':['gop','minidp'],'structures':['displayobjectinfo','dce_info','gpio_pin_lut','firmwareinfo'],
        'driver':['ATOM connector/encoder path consumers','HPD/DDC/AUX mapping','Linux DRM/KMS or Windows display initialization'],
        'messages':['RequestDisplayClockByFreq'],
        'hardware':['board-specific connector electrical routing UNKNOWN','EDID and HPD observations','DisplayPort link training'],
        'modification_need':'UNKNOWN; display-device mask alone is not sufficient evidence'},
    'core_clock':{
        'modules':['core_clock'],'structures':['powerplayinfo','smc_dpm_info','asic_profiling_info'],
        'driver':['pp_dpm_sclk state bounds','legacy Linux PP_OVERDRIVE_MASK policy bit and per-state clock/voltage tuple','manual-mode prerequisites'],
        'messages':['SetSoftMinGfxclkByIndex','SetSoftMaxGfxclkByIndex'],
        'hardware':['actual applied clock','board-safe envelope','thermal/fault supervision'],
        'modification_need':'UNKNOWN; source supports stock runtime interfaces when exposed'},
    'hbm_clock':{
        'modules':['hbm_clock'],'structures':['powerplayinfo','smc_dpm_info','vram_info','umc_info'],
        'driver':['pp_dpm_mclk state bounds','OverDrive MCLK tuple','VDDC and SoC dependency updates'],
        'messages':['SetSoftMinUclkByIndex','SetSoftMaxUclkByIndex'],
        'hardware':['HBM2 identity and integrity','unidentified UMC PHY data preserved','actual clock and stability'],
        'modification_need':'UNKNOWN; runtime-first experiment after board qualification'},
    'soc_clock':{
        'modules':['soc_clock'],'structures':['powerplayinfo','smc_dpm_info'],
        'driver':['pp_dpm_socclk source path uses indexes','SoC and memory voltage/clock dependencies'],
        'messages':['SetSoftMinSocclkByIndex','SetSoftMaxSocclkByIndex'],
        'hardware':['SoC DPM availability','board-safe dependency envelope'],
        'modification_need':'UNKNOWN; continuous MHz control is not implied by DPM-index support'},
    'voltage':{
        'modules':['voltage'],'structures':['powerplayinfo','smc_dpm_info','asic_profiling_info','voltageobject_info'],
        'driver':['legacy OverDrive VDDC tuples and Linux policy gate','AVFS/eFuse dependencies','actual regulator and rail verification'],
        'messages':['SetFloorSocVoltage'],
        'hardware':['verified VRM/rail identity','requested versus actual VDDC','VDDCI/MVDD support UNKNOWN','electrical protections retained'],
        'modification_need':'UNKNOWN; boot SoC-floor message is not general runtime voltage permission'},
    'power_cap':{
        'modules':['powerplay','thermal'],'structures':['powerplayinfo','smc_dpm_info'],
        'driver':['hwmon power1_cap unit conversion','package power tracking feature gate','selected cap readback is cached driver state'],
        'messages':['SetPptLimit'],
        'hardware':['verified board-safe operating envelope','independent power measurements','thermal and current protections'],
        'modification_need':'UNKNOWN; runtime cap path exists, so firmware changes are not established as necessary'},
    'cooling':{
        'modules':['fan','thermal'],'structures':['powerplayinfo','smc_dpm_info'],
        'driver':['observed hwmon sensors and fan-controller interfaces','external cooling supervisor'],
        'messages':['SetFanTemperatureTarget'],
        'hardware':['verified connector voltage/pinout','independent airflow and tachometer feedback','sensor freshness and failure response'],
        'modification_need':'UNKNOWN; source declarations do not establish an onboard MI25 fan'},
    'multi_gpu':{
        'modules':['multi_gpu','pcie'],'structures':['firmwareinfo','vram_usagebyfirmware','powerplayinfo'],
        'driver':['per-device AMDGPU/Windows initialization','independent resource and render-node admission','BAR/NUMA/topology and reset isolation'],
        'messages':[],
        'hardware':['independently qualified cards','x16/x8/x4 link budgets','per-card cooling and recovery','peer access NOT_RUN'],
        'modification_need':'UNKNOWN; firmware, motherboard and driver limitations must be distinguished'},
}


def supported_revisions():
    result={}
    for index,major,minor in (*FIXED,*DECODERS):
        if index in DATA_NAMES:result.setdefault(DATA_NAMES[index],set()).add((major,minor))
    result.update(powerplayinfo={(8,1)},smc_dpm_info={(3,1)},displayobjectinfo={(1,4)})
    return result


def matrix(report=None):
    if report is not None and (not isinstance(report,dict) or (report.get('atom') is not None and not isinstance(report['atom'],dict))):raise RomError('parsed ROM report object required')
    catalog=json.loads(CATALOG.read_text());inventory=smu_inventory();commands={r['name']:r for r in inventory['commands']}
    tables={r['name']:r for r in (report or {}).get('atom',{}).get('data_tables',[])} if (report or {}).get('atom') else {}
    supported=supported_revisions();rows=[]
    for name,feature in FEATURES.items():
        structs=[]
        for table in feature['structures']:
            region=tables.get(table)
            structs.append({'name':table,'presence':'OBSERVED' if region else 'NOT_OBSERVED' if report else 'NOT_INSPECTED',
                            'offset':region['offset'] if region else None,'length':region['size'] if region else None,
                            'revision':region['revision'] if region else None,
                            'revision_support':('SOURCE_SUPPORTED' if tuple(region['revision']) in supported.get(table,set()) else 'UNKNOWN') if region else 'UNKNOWN',
                            'confidence':'SOURCE_SUPPORTED' if region and tuple(region['revision']) in supported.get(table,set()) else 'UNKNOWN'})
        messages=[]
        for command in feature['messages']:
            if command not in commands:raise RomError('feature references an undeclared SMU command: '+command)
            entry=commands[command]
            messages.append({'name':command,'id':entry['id'],'confidence':entry['confidence'],'kind':entry['semantics']['kind'],
                             'mailbox_writes_required':True,'physical_execution':'DISABLED','evidence':entry['declaration'],
                             'admission':'HARDWARE_VALIDATION_REQUIRED'})
        rows.append({'feature':name,'modules':feature['modules'],'structures':structs,'required_driver_behavior':feature['driver'],
                     'linux_reference_smu_commands':messages,'windows_smu_behavior':'UNKNOWN; Linux ABI is not Windows driver proof',
                     'hardware_dependencies':feature['hardware'],'firmware_change_necessity':feature['modification_need'],
                     'implementation':'existing analysis/preview components; capability application unqualified',
                     'confidence':'SOURCE_SUPPORTED','physical_validation':'NOT_RUN','qualification':'BLOCKED',
                     'sources':['firmware/branches/catalog.json','firmware/analysis/phase9/smu-commands.json',HWMGR]})
    return {'schema_version':1,'scope':'OFFLINE_FEATURE_DEPENDENCY_MATRIX','source_rom_sha256':report['sha256'] if report else None,
            'branches':catalog['branches'],'features':rows,'module_dependencies':catalog['modules'],
            'production_foundation':None,'hardware_qualification':'BLOCKED','firmware_mutation_enabled':False,
            'unknown_bytes_policy':'preserve every unidentified byte; no bytes emitted by this interface',
            'electrical_protections':'retained','original_backups':'required separately; never output or overwritten here'}


def plan(raw,spec,donors=None):
    required={'schema_version','branch','board','source_sha256','features','module_donors'}
    if not isinstance(spec,dict) or set(spec)!=required or type(spec['schema_version']) is not int or spec['schema_version']!=1:
        raise RomError('exact versioned feature specification required; authorization labels are not accepted')
    selected=spec['features'];catalog=json.loads(CATALOG.read_text())
    if not isinstance(selected,list) or not selected or any(not isinstance(name,str) for name in selected) or len(set(selected))!=len(selected) or set(selected)-FEATURES.keys():raise RomError('unique known features required')
    if not isinstance(spec['branch'],str) or spec['branch'] not in catalog['branches'] or not isinstance(spec['board'],str) or not spec['board'].strip() or len(spec['board'])>256:raise RomError('known branch and explicit bounded research board label required')
    if not isinstance(spec['source_sha256'],str) or sha256(raw).hexdigest()!=spec['source_sha256']:raise RomError('source ROM digest differs')
    report=analyze_rom(raw);donors={} if donors is None else donors
    if not isinstance(donors,dict) or len(donors)>8 or 'base' in donors or any(not isinstance(name,str) or not re.fullmatch('[A-Za-z0-9_-]{1,32}',name) for name in donors):raise RomError('bounded donor aliases required; base is reserved')
    donor_reports={'base':report,**{name:analyze_rom(body) for name,body in donors.items()}}
    modules=set()
    def include(module,chain):
        if module in chain:raise RomError('cyclic feature module dependency')
        if module not in catalog['modules']:return
        modules.add(module)
        for dependency in catalog['modules'][module]:include(dependency,chain|{module})
    for name in selected:
        for module in FEATURES[name]['modules']:include(module,set())
    assignments=spec['module_donors']
    if not isinstance(assignments,dict) or set(assignments)-modules or any(not isinstance(alias,str) or alias not in donor_reports for alias in assignments.values()):raise RomError('known selected modules and supplied donors required')
    assignments={module:assignments.get(module,'base') for module in sorted(modules)}
    composition=compose(spec['branch'],spec['board'],report,assignments,donor_reports)
    dependencies=graph(report,sorted(modules),{name:r for name,r in donor_reports.items() if name!='base'})
    features=matrix(report);chosen=[r for r in features['features'] if r['feature'] in selected]
    unknown=[{'feature':r['feature'],'structure':t['name'],'revision':t['revision'],'reason':'absent or unsupported/unestablished structure revision'}
             for r in chosen for t in r['structures'] if t['presence']!='OBSERVED' or t['revision_support']!='SOURCE_SUPPORTED']
    result={'schema_version':1,'scope':'OFFLINE_FEATURE_COMPOSITION_PLAN','source_sha256':report['sha256'],'branch':spec['branch'],
            'board_restriction':spec['board'],'features':chosen,'composition':composition,'dependencies':dependencies,
            'unresolved_structures':unknown,'status':'BLOCKED','construction_status':'DISABLED_PHASE9',
            'firmware_mutation_enabled':False,'flashable':False,'hardware_qualified':False,'production_foundation':None,
            'minimum_proven_modifications':[],'empty_modification_list_meaning':'No mutation is established; not proof that no changes are needed.',
            'input_preservation':{'source_sha256_before':spec['source_sha256'],'source_sha256_after':sha256(raw).hexdigest(),'unknown_bytes_modified':False},
            'required_before_any_future_image':['verified physical original and board revision','three matching independent SPI reads','known ROM capacity',
                                              'source/donor and structure dependency review','exact byte/reverse diff and integrity review',
                                              'electrical/thermal protection preservation','confirmed independent recovery','separate explicit authorization']}
    result['manifest_sha256']=sealed(result)
    return result


def main():
    p=argparse.ArgumentParser(description=__doc__);sub=p.add_subparsers(dest='command',required=True)
    c=sub.add_parser('matrix');c.add_argument('--rom',type=Path)
    c=sub.add_parser('plan');c.add_argument('specification',type=Path)
    args=p.parse_args()
    try:
        if args.command=='matrix':result=matrix(read_rom(args.rom)[1] if args.rom else None)
        else:
            path=args.specification
            if path.is_symlink() or not path.is_file() or path.stat().st_size>65536:raise RomError('bounded regular feature specification required')
            from control.capabilities import decode
            spec=decode(path.read_bytes());source=spec.pop('source');donors=spec.pop('donors',{})
            raw,_=read_rom(path.parent/source)
            result=plan(raw,spec,{name:read_rom(path.parent/location)[0] for name,location in donors.items()})
        print(json.dumps(result,indent=2,allow_nan=False))
    except (OSError,ValueError,KeyError,TypeError) as exc:p.exit(2,f'Feature planning: {exc}\n')


if __name__=='__main__':main()
