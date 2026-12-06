"""Unified offline Vega control capabilities; this module has no hardware writer.

Driver encoding ranges and imported observations never establish a safe board
envelope. Phase9 prohibits every physical tuning operation, including cap
reductions supported by a separate legacy administrator-admission path.
"""
import argparse
from copy import deepcopy
from hashlib import sha256
import json
import math
from pathlib import Path
import re

from .adapters import discover as adapters, plan as adapter_plan, AMDGPU_PM, VEGA10, PERFORMANCE
from .sysfs import ControlError, dpm_levels, number, whole_watt_cap

BDF=re.compile(r'[0-9a-f]{4}:[0-9a-f]{2}:[01][0-9a-f]\.[0-7]')
DIGEST=re.compile(r'[a-f0-9]{64}')
POLICY='Phase9 is offline-only: physical clocks, voltages, power, fans and firmware writes are not authorized.'
WINDOWS_ADL='https://github.com/GPUOpen-LibrariesAndSDKs/display-library/blob/84c881cb2136f04287eb3af12de00a9e2867aa9e/Public-Documents/html/overdriveN_8h.html'
AMD=AMDGPU_PM.rsplit('pm/',1)[0]
LEGACY_OD_POLICY={
    'confidence':'SOURCE_SUPPORTED','namespace':'LINUX_LEGACY_PP_FEATURE_MASK',
    'overdrive_mask':0x4000,'overdrive_bit':14,'pinned_default_mask':0xfff7bfff,
    'enabled_in_pinned_default':False,'current_loaded_mask':None,'current_loaded_mask_status':'NOT_OBSERVED',
    'smu_namespace_relationship':'Distinct from SMU9 FEATURE_* enable bitmap; numeric bit positions are not interchangeable.',
    'physical_change_enabled':False,
    'sources':[AMD+'amdgpu/amdgpu_drv.c#L183-L187',AMD+'include/amd_shared.h#L226',
               AMD+'amdgpu/amdgpu_device.c#L2559-L2565',AMDGPU_PM+'powerplay/amd_powerplay.c#L57',
               AMDGPU_PM+'powerplay/hwmgr/hwmgr.c#L462-L463'],
    'scope':'Pinned default and driver source path only; configured host policy, firmware exposure and SMU admission still require independent observations.',
}

DEFINITIONS={
    'core_dpm_range':('core_states','state_index','GPU minimum/maximum DPM state',[VEGA10+'#L4274-L4291'],['GFXCLK DPM enabled','manual performance mode','SMU soft-index admission']),
    'hbm_dpm_range':('hbm_states','state_index','HBM2 minimum/maximum DPM state',[VEGA10+'#L4293-L4311'],['UCLK DPM enabled','manual performance mode','SMU soft-index admission']),
    'soc_dpm_range':('soc_states','state_index','SoC minimum/maximum DPM state',[VEGA10+'#L4313-L4331'],['SOCCLK DPM enabled','manual performance mode','SMU soft-index admission']),
    'core_clock_state':('voltage_frequency','MHz','GPU per-state frequency',[VEGA10+'#L5418-L5458',VEGA10+'#L5591-L5658'],['OverDrive enabled','observed SCLK state and range','VDDC dependency unchanged in this preview']),
    'hbm_clock_state':('voltage_frequency','MHz','HBM2 per-state frequency',[VEGA10+'#L5418-L5458',VEGA10+'#L5530-L5590'],['OverDrive enabled','observed MCLK state and range','VDDC lookup and SoC dependencies require review']),
    'core_voltage_state':('voltage_frequency','mV requested VDDC','GPU per-state VDDC request',[VEGA10+'#L5418-L5458',VEGA10+'#L5591-L5658'],['OverDrive enabled','observed VDDC encoding range','factory AVFS/eFuse curve and actual rail behavior unvalidated']),
    'hbm_vddc_state':('voltage_frequency','mV requested VDDC','VDDC dependency associated with an HBM2 state',[VEGA10+'#L5530-L5590'],['OverDrive enabled','this is not a direct HBM2/MVDD/VDDCI voltage control','SoC and lookup table side effects']),
    'power_cap':('power_cap','uW selected cap','Package power-cap request',[AMDGPU_PM+'powerplay/hwmgr/vega10_powertune.c#L1275-L1285'],['package power tracking feature enabled','separate board-power measurement','verified board envelope before future experiments']),
    'performance_mode':('performance_level','named mode','Driver performance mode',[VEGA10+'#L4341-L4450'],['known original mode','peak mode fan side effects excluded']),
    'power_profile':('power_profile','observed index','Driver workload power profile',[VEGA10+'#L5367-L5417'],['known original preset','MI25 profile mask encoding differs from alternate PCI IDs']),
    'fan_pwm':('fan_pwm','0..255 PWM request','Onboard PWM where actually exposed',[AMDGPU_PM+'amdgpu_pm.c'],['verified fan controller and wiring','independent tachometer feedback','passive MI25 may not expose controllable onboard cooling']),
}
UNRESOLVED={
    'soc_frequency_MHz':'Vega10 forced SoC path accepts DPM indexes; a separate MHz write encoding is not established here.',
    'core_voltage_offset':'No independently established legacy Vega10 offset interface; per-state VDDC tuples are a different operation.',
    'voltage_frequency_curve':'Legacy Vega10 per-state tuples are exposed; modern continuous curve semantics are not established.',
    'vddci_voltage':'A VDDC dependency displayed under MCLK is not VDDCI rail control.',
    'mvdd_voltage':'Direct HBM2 memory-rail voltage control is not established.',
    'fan_curve':'External cooling framework exists; onboard programmable curve admission is unverified.',
    'powerplay_upload':'Binary table upload can reinitialize power management; no offline-to-live route is provided.',
}


def basis(snapshot):
    """Bind configuration and identity, excluding transient workload telemetry."""
    if not isinstance(snapshot,dict) or any(not isinstance(snapshot.get(k,{}),dict) for k in ('identity','interfaces','hwmon')):
        raise ControlError('snapshot and interface/sensor objects required')
    if any(not isinstance(key,str) or not isinstance(v,dict) for kind in ('interfaces','hwmon') for key,v in snapshot.get(kind,{}).items()):raise ControlError('named interface and sensor entries must be objects')
    interfaces=deepcopy(snapshot.get('interfaces',{}))
    for key,entry in interfaces.items():
        if key.startswith('pp_dpm_') and isinstance(entry,dict) and isinstance(entry.get('text'),str):
            entry['text']='\n'.join(line.replace('*','').rstrip() for line in entry['text'].splitlines())
    sensors={name:{k:v for k,v in data.items() if k in ('power1_cap','power1_cap_min','power1_cap_max','pwm1','pwm1_enable')}
             for name,data in snapshot.get('hwmon',{}).items()}
    data={'identity':snapshot.get('identity'),'fingerprint':snapshot.get('fingerprint'),'interfaces':interfaces,
          'hwmon':sensors,'access':snapshot.get('access')}
    return sha256(json.dumps(data,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()


def matrix(snapshot, platform='Linux'):
    if platform not in ('Linux','Windows'):raise ControlError('known backend platform required')
    basis_digest=basis(snapshot)
    identity=snapshot.get('identity',{});fingerprint=snapshot.get('fingerprint');bdf=identity.get('bdf')
    bound=isinstance(bdf,str) and bool(BDF.fullmatch(bdf)) and isinstance(fingerprint,str) and bool(DIGEST.fullmatch(fingerprint))
    target=identity.get('vendor')=='0x1002' and identity.get('device') in ('0x6860','0x6861')
    known=adapters(snapshot) if platform=='Linux' else {}
    controls={}
    for name,(adapter,unit,label,sources,dependencies) in DEFINITIONS.items():
        observed=known.get(adapter,{})
        if platform=='Windows':
            source_state='UNRESOLVED';exposure='UNRESOLVED';reason='No MI25-bound Windows tuning API capability response has been qualified.'
        elif not target or identity.get('driver')!='amdgpu':
            source_state='SOURCE_SUPPORTED';exposure='UNSUPPORTED';reason='Observed identity/driver is outside the Vega10 AMDGPU backend.'
        elif observed.get('parse_error'):
            source_state='SOURCE_SUPPORTED';exposure='MALFORMED';reason=observed['parse_error']
        elif not observed.get('present'):
            source_state='SOURCE_SUPPORTED';exposure='MISSING';reason='Interface is not present in this device observation.'
        else:
            source_state='SOURCE_SUPPORTED';exposure='EXPOSED';reason='Source-supported interface observed; execution and electrical limits remain unvalidated.'
        limits={};states=[]
        if adapter.endswith('_states'):
            states=dpm_levels(observed.get('readback'))
            indices=[s['level'] for s in states if type(s['level']) is int]
            lines=[line for line in (observed.get('readback') or '').splitlines() if line.strip()]
            if exposure=='EXPOSED' and (not indices or len(indices)!=len(set(indices)) or len(lines)!=len(states) or any(not 0<=i<=31 for i in indices)):
                exposure='MALFORMED';reason='No complete unambiguous clock-state records.'
            limits={'states':[{'index':s['level'],'clock_MHz':s['clock_MHz']} for s in states if type(s['level']) is int]}
        elif adapter=='voltage_frequency':
            domain='mclk' if name.startswith('hbm') else 'sclk'
            states=observed.get('observed_states',{}).get(domain,{})
            limits={'domain':domain,'driver_ranges':observed.get('driver_ranges',{}),'states':states}
            ranges=limits['driver_ranges']
            if exposure=='EXPOSED' and (not states or not {domain.upper(),'VDDC'}<=ranges.keys() or
                    ranges[domain.upper()]['unit'].lower()!='mhz' or ranges['VDDC']['unit'].lower()!='mv'):
                exposure='MALFORMED';reason='Legacy clock/voltage state and correctly typed ranges were not decoded.'
        elif adapter=='power_cap':
            limits={'minimum':observed.get('driver_limits_uW',[None,None])[0],'maximum':observed.get('driver_limits_uW',[None,None])[1]}
            current=number(observed.get('readback'));low,high=limits.values()
            if exposure=='EXPOSED' and (None in (current,low,high) or not 0<low<=current<=high or not whole_watt_cap(current)):
                exposure='MALFORMED';reason='Unambiguous whole-watt selected cap and valid driver bounds required.'
        elif adapter=='fan_pwm':
            pwm=number(observed.get('readback'))
            if exposure=='EXPOSED' and (pwm is None or not 0<=pwm<=255 or observed.get('fan_mode') not in (1,2)):
                exposure='MALFORMED';reason='Unambiguous PWM and original controller mode required.'
        encoding_ready=bound and exposure=='EXPOSED'
        current_mode=known.get('performance_level',{}).get('readback')
        if adapter in ('voltage_frequency','core_states','hbm_states','soc_states','power_profile','performance_level'):
            if current_mode not in PERFORMANCE:
                encoding_ready=False;reason+=' Original performance mode is unknown; restoration prerequisites are missing.'
            elif current_mode=='profile_peak':
                encoding_ready=False;reason+=' Leaving peak mode has fan-control side effects and is excluded from previews.'
        controls[name]={'label':label,'adapter':adapter,'units':unit if platform=='Linux' else 'UNRESOLVED_WINDOWS_ENCODING','source_support':source_state,'driver_exposure':exposure,
                        'read_only_discovery':platform=='Linux' and exposure=='EXPOSED','offline_preview_available':encoding_ready,
                        'driver_write_permission_as_caller':observed.get('writable_as_caller'),
                        'hardware_validation_eligibility':'REQUIRES_INDEPENDENT_STOCK_AND_BOARD_EVIDENCE' if target and exposure=='EXPOSED' else 'UNRESOLVED',
                        'reported_encoding_limits':limits,'hardware_safe_limits':{'status':'UNKNOWN','values':None},
                        'write_enabled':False,'physical_validation':'NOT_RUN','blockers':[POLICY,reason],
                        'dependencies':dependencies,'sources':sources if platform=='Linux' else [WINDOWS_ADL],
                        'windows_api_status':'API_DECLARATIONS_ONLY_NO_MI25_SUPPORT_CLAIM' if platform=='Windows' else None}
    for name,reason in UNRESOLVED.items():
        controls[name]={'label':name.replace('_',' '),'source_support':'UNKNOWN','driver_exposure':'UNRESOLVED',
                        'offline_preview_available':False,'write_enabled':False,'physical_validation':'NOT_RUN',
                        'hardware_safe_limits':{'status':'UNKNOWN','values':None},'blockers':[POLICY,reason]}
    return {'schema_version':1,'platform':platform,'scope':'OFFLINE_CAPABILITY_ANALYSIS','identity':identity,'fingerprint':fingerprint,
            'binding_status':'BOUND_OBSERVATION' if bound else 'UNBOUND_OBSERVATION','basis_sha256':basis_digest,
            'hardware_write_authority':False,'phase_policy':POLICY,'controls':controls,
            'linux_overdrive_policy':deepcopy(LEGACY_OD_POLICY) if platform=='Linux' else None,
            'power_targets_W':[150,175,200,250,300],'power_targets_status':'RESEARCH_ONLY_NOT_OPERATING_LIMITS',
            'physical_validation':'NOT_RUN','source_semantics':'Kernel source support does not establish board/SMU admission.'}


def fleet(report, platform='Linux'):
    if not isinstance(report,dict) or not isinstance(report.get('devices'),list) or len(report['devices'])>32:raise ControlError('bounded device inventory required')
    if any(not isinstance(r,dict) or not isinstance(r.get('identity',{}),dict) or
           (r.get('identity',{}).get('bdf') is not None and not isinstance(r['identity']['bdf'],str)) or
           (r.get('fingerprint') is not None and not isinstance(r['fingerprint'],str)) for r in report['devices']):
        raise ControlError('device identity objects and string fingerprints required')
    rows=report['devices'];bdfs=[r.get('identity',{}).get('bdf') for r in rows];fingerprints=[r.get('fingerprint') for r in rows if r.get('fingerprint')]
    duplicate_bdf={value for value in bdfs if value is not None and bdfs.count(value)>1}
    duplicate_fp={value for value in fingerprints if fingerprints.count(value)>1}
    output=[]
    for row in rows:
        item=matrix(row,platform)
        if item['identity'].get('bdf') in duplicate_bdf or item['fingerprint'] in duplicate_fp:
            item['binding_status']='AMBIGUOUS';item['identity_error']='Duplicate device address or physical fingerprint.'
            for control in item['controls'].values():control['offline_preview_available']=False
        output.append(item)
    return {'schema_version':1,'scope':'OFFLINE_CAPABILITY_INVENTORY','platform':platform,'devices':output,
            'hardware_write_authority':False,'physical_validation':'NOT_RUN','aggregate_memory_is_unified':False}


def preview(snapshot, request, platform='Linux'):
    if platform!='Linux':raise ControlError('Windows tuning encoding and board admission are unresolved; no write preview is fabricated')
    if not isinstance(request,dict) or set(request)!={'schema_version','binding','requests'} or type(request['schema_version']) is not int or request['schema_version']!=1:
        raise ControlError('versioned exact offline configuration schema required')
    caps=matrix(snapshot,platform);binding=request['binding']
    expected={'bdf':snapshot.get('identity',{}).get('bdf'),'fingerprint':snapshot.get('fingerprint'),'basis_sha256':caps['basis_sha256']}
    if caps['binding_status']!='BOUND_OBSERVATION' or binding!=expected:raise ControlError('configuration belongs to a stale, unbound or different device snapshot')
    requests=request['requests']
    if not isinstance(requests,list) or not 1<=len(requests)<=8:raise ControlError('one to eight explicit changes required')
    results=[];touched=set();changed={};names=set()
    for item in requests:
        if not isinstance(item,dict) or set(item)!={'control','parameters'}:raise ControlError('named control and structured parameters required')
        name=item['control'];parameters=item['parameters']
        if not isinstance(name,str) or name not in DEFINITIONS or not caps['controls'][name]['offline_preview_available'] or not isinstance(parameters,dict):raise ControlError('unsupported, missing or malformed control')
        adapter=DEFINITIONS[name][0]
        if adapter=='voltage_frequency':
            frequency=name.endswith('clock_state');keys={'level','clock_MHz' if frequency else 'voltage_mV','expected'}
            if set(parameters)!=keys or not isinstance(parameters.get('expected'),dict) or set(parameters['expected'])!={'clock_MHz','voltage_mV'}:
                raise ControlError('one exact original state and one explicit clock or voltage value required')
            if any(type(value) is not int for value in parameters['expected'].values()):
                raise ControlError('exact original clock and voltage must be integers, not boolean or nonfinite values')
            domain='mclk' if name.startswith('hbm') else 'sclk';level=parameters['level'];cell=(domain,level)
            if type(level) is not int or cell in touched:raise ControlError('overlapping clock/voltage state modifications')
            touched.add(cell)
            values={**parameters['expected'],**{key:value for key,value in parameters.items() if key in ('clock_MHz','voltage_mV')}}
            parameters={'domain':domain,'level':level,**values,'expected':parameters['expected']}
            changed.setdefault(domain,{})[level]=values
        else:
            if adapter in names:raise ControlError('duplicate adapter modification')
            names.add(adapter)
        result=adapter_plan(snapshot,adapter,parameters)
        results.append({'control':name,'encoding_status':'PASS','transaction':result,
                        'hardware_safety':'UNKNOWN','physical_write_authority':False})
    # Validate the complete requested clock ordering, not each edit in isolation.
    observed=adapters(snapshot).get('voltage_frequency',{}).get('observed_states',{})
    for domain,updates in changed.items():
        states={**observed[domain],**updates};values=[states[i]['clock_MHz'] for i in sorted(states)]
        if values!=sorted(values):raise ControlError('combined edits invert the clock-state order')
    return {'schema_version':1,'status':'PASS','scope':'OFFLINE_ENCODING_PREVIEW','binding':expected,'changes':results,
            'hardware_execution':'BLOCKED','hardware_write_authority':False,'phase_policy':POLICY,
            'hardware_safe_bounds':'UNKNOWN; driver numeric acceptance is not an electrical operating envelope',
            'combined_execution':'NOT_IMPLEMENTED; individual plans are research artifacts, not a live transaction sequence',
            'journal_template':{'status':'NOT_RUN','binding':expected,'original_configuration':basis(snapshot),
                                'rollback_complete':all(r['transaction']['rollback_complete'] for r in results),
                                'required_future_checks':['independent Stock baseline','reviewed board limits','cooling and fault supervision','requested versus applied values','readback after restore']}}


def decode(raw):
    if not isinstance(raw,(str,bytes)) or len(raw)>1024**2:raise ControlError('bounded JSON data required')
    def unique(pairs):
        data={}
        for key,value in pairs:
            if key in data:raise ControlError('duplicate JSON key')
            data[key]=value
        return data
    def invalid(value):raise ControlError('nonfinite JSON input')
    def finite(value):
        result=float(value)
        if not math.isfinite(result):invalid(value)
        return result
    return json.loads(raw,object_pairs_hook=unique,parse_constant=invalid,parse_float=finite)


def load(path):
    path=Path(path)
    if path.is_symlink() or not path.is_file() or path.stat().st_size>1024**2:raise ControlError('bounded regular JSON input required')
    return decode(path.read_bytes())


def main():
    parser=argparse.ArgumentParser(description=__doc__);sub=parser.add_subparsers(dest='command',required=True)
    for name in ('inspect','preview'):
        command=sub.add_parser(name);command.add_argument('snapshot',type=Path);command.add_argument('--platform',choices=('Linux','Windows'),default='Linux')
        if name=='preview':command.add_argument('configuration',type=Path)
    args=parser.parse_args()
    try:
        snapshot=load(args.snapshot)
        result=matrix(snapshot,args.platform) if args.command=='inspect' else preview(snapshot,load(args.configuration),args.platform)
        print(json.dumps(result,indent=2,allow_nan=False))
    except (OSError,ValueError,KeyError,TypeError,ControlError) as exc:parser.exit(2,f'Offline capability analysis: {exc}\n')


if __name__=='__main__':main()
