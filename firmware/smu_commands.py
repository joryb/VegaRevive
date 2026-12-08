"""Version-bound Vega10 SMU mailbox inventory and offline word decoder.

This module never opens a device, issues ioctls, accesses registers or sends a
mailbox request. Even firmware queries require writes and are disabled here.
"""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import stat
from . import csource

HERE=Path(__file__).resolve().parent
INVENTORY=HERE/'analysis/phase9/smu-commands.json'
COMMIT='adc218676eef25575469234709c2d87185ca223a'
BASE=f'https://github.com/torvalds/linux/blob/{COMMIT}/'
CALLS=r'smum_send_msg_to_smc(?:_with_parameter)?|smu9_send_msg_to_smc(?:_with_parameter)?'
INDEX_DOMAINS={'Gfxclk':8,'Uclk':4,'Socclk':8,'Uvd':8,'Vce':8,'Link':2}


def bounded_read(path,limit):
    """Reject special files before and after open, and bound the actual read."""
    path=Path(path)
    initial=path.lstat()
    if not stat.S_ISREG(initial.st_mode) or initial.st_size>limit:raise ValueError('bounded regular offline input required')
    fd=os.open(path,os.O_RDONLY|getattr(os,'O_BINARY',0)|getattr(os,'O_NOFOLLOW',0)|getattr(os,'O_NONBLOCK',0))
    with os.fdopen(fd,'rb') as stream:
        before=os.fstat(stream.fileno())
        if (not stat.S_ISREG(before.st_mode) or before.st_size>limit or
                (initial.st_dev,initial.st_ino)!=(before.st_dev,before.st_ino)):
            raise ValueError('offline input changed or is not a bounded regular file')
        raw=stream.read(limit+1);after=os.fstat(stream.fileno())
        if len(raw)>limit or (before.st_dev,before.st_ino,before.st_size,before.st_mtime_ns)!=(after.st_dev,after.st_ino,after.st_size,after.st_mtime_ns):
            raise ValueError('offline input changed while reading or exceeds bounds')
    return raw


def definitions(text,prefix):
    result=[]
    for m in re.finditer(r'^[ \t]*#define[ \t]+('+re.escape(prefix)+r'\w+)[ \t]+(0x[0-9a-fA-F]+|[0-9]+)\b',csource.mask(text),re.M):
        result.append({'name':m[1][len(prefix):],'value':int(m[2],0),'line':text.count('\n',0,m.start())+1})
    if len({r['name'] for r in result})!=len(result):raise ValueError('duplicate source macro')
    return result


def semantics(name):
    result={'kind':'QUERY' if name.startswith(('Get','Read')) else 'MUTATING_OR_STATEFUL',
            'parameter':'UNKNOWN','parameter_unit':None,'return_argument':'UNKNOWN','driver_conditions':[],
            'hardware_admission':'UNKNOWN','physical_execution':'DISABLED','mailbox_writes_required':True}
    if name.startswith(('SetSoftMin','SetSoftMax','SetHardMin')) and name.endswith('ByIndex'):
        domain=next((d for d in INDEX_DOMAINS if d in name),None)
        if domain:
            result.update(parameter='DPM table index, not frequency',parameter_unit='index',
                          abi_index_capacity=INDEX_DOMAINS[domain],domain=domain,
                          driver_conditions=['matching DPM domain is not disabled','selected state exists in the runtime table',
                                             'SMU accepts request; reported host success is insufficient'])
    elif name in ('EnableSmuFeatures','DisableSmuFeatures'):
        result.update(parameter='32-bit feature mask',parameter_unit='bitmask',driver_conditions=['physical function only in vega10_enable_smc_features'])
    elif name=='GetEnabledSmuFeatures':result['return_argument']='32-bit enabled feature mask; wrapper expands to uint64_t'
    elif name=='SetPptLimit':
        result.update(parameter='driver n, selected package power limit',parameter_unit='W (driver path)',
                      driver_conditions=['registry_data.enable_pkg_pwr_tracking_feature; otherwise routine returns zero without sending'],
                      measurement_scope='SMU package policy request; not external measured total board power')
    elif name=='GetCurrPkgPwr':result.update(return_argument='driver expects integer watts and shifts left8 for legacy fixed-point sensor ABI',return_unit='W (driver expectation)')
    elif name=='RequestDisplayClockByFreq':result.update(parameter='bits31:16 frequency MHz; bits15:0 DSPCLK selector',parameter_unit='packed word')
    elif name=='SetFloorSocVoltage':result.update(parameter='boot_up_values.usVddc *4; zero used to release boot lock',parameter_unit='quarter mV (boot path)',driver_conditions=['nonzero boot VDDC in initialization; separate runtime unlock path sends0'])
    elif name=='SetMinDeepSleepDcefclk':result.update(parameter='boot DCEF clock divided by100',parameter_unit='MHz (driver conversion)')
    elif name in ('SetSocVidOffset','SetMemVidOffset','GetSocVidOffset','GetMemVidOffset'):
        result.update(parameter='UNKNOWN; name is not a millivolt encoding specification',driver_conditions=['no matching consumer established in selected source files'])
    elif name=='GetClockFreqMHz':result.update(parameter='clock selector enum; value definitions not inferred from name',return_argument='clock frequency expected by driver',return_unit='MHz (driver expectation)')
    elif name in ('GetAverageGfxclkActualFrequency','GetAverageGfxclkFrequency','GetAverageSocclkFrequency','GetAverageUclkFrequency'):
        result.update(return_argument='frequency word; exact selected consumer conversion retained separately')
    elif name.startswith('TransferTable'):
        result.update(parameter='TABLE_* identifier; host DMA address configured separately',parameter_unit='table_id',
                      driver_conditions=['valid allocated table version and size','host memory coherency and address setup',
                                         'Dram2Smu path skips VF updates while SMC RAM is running'])
    return result


def generate(directory):
    directory=Path(directory);manifest=json.loads(bounded_read(directory/'sources.json',512*1024))
    if manifest.get('commit')!=COMMIT:raise ValueError('pinned kernel source revision required')
    trusted=json.loads(bounded_read(HERE/'analysis/phase9/smu-source-lock.json',512*1024))
    if manifest!=trusted:raise ValueError('cached source manifest differs from the reviewed pinned source lock')
    if len({r['file'] for r in manifest['files']})!=len(manifest['files']):raise ValueError('duplicate cached source name')
    files={};refs={}
    for row in manifest['files']:
        if Path(row['file']).name!=row['file']:raise ValueError('unsafe cached source name')
        p=directory/row['file']
        raw=bounded_read(p,2*1024**2)
        if len(raw)!=row['bytes'] or sha256(raw).hexdigest()!=row['sha256']:raise ValueError('source hash differs: '+row['file'])
        files[row['file']]=raw.decode();refs[row['file']]=row
    needed={'vega10_ppsmc.h','smu9_driver_if.h','smu9_smumgr.c','vega10_hwmgr.c','vega10_powertune.c','vega10_smumgr.c','smumgr.c','smu9.h'}
    if not needed<=files.keys():raise ValueError('incomplete pinned command/consumer source set')
    declared=definitions(files['vega10_ppsmc.h'],'PPSMC_MSG_')
    if len({r['value'] for r in declared})!=len(declared):raise ValueError('ambiguous message identifiers')
    by_name={r['name']:r for r in declared};unresolved=[];calls={name:[] for name in by_name}
    def reference(file,line):return {'url':BASE+refs[file]['path']+'#L'+str(line),'sha256':refs[file]['sha256'],'file':file,'line':line}
    for file,text in sorted(files.items()):
        if not file.endswith('.c'):continue
        for call in csource.calls(text,CALLS):
            args=call['arguments']
            if len(args)<2:raise ValueError('malformed selected mailbox call')
            literal=re.fullmatch(r'PPSMC_MSG_(\w+)',args[1])
            info={'api':call['api'],'function':call['function'],'source':reference(file,call['line']),
                  'last_line':call['last_line'],'parameter_expression':args[2] if call['api'].endswith('_with_parameter') and len(args)>2 else None,
                  'response_pointer_expression':args[-1] if call['api'].startswith('smum_') else None,
                  'control_flow':'lexical call site only; condition feasibility not automatically proven'}
            if literal and literal[1] in by_name:calls[literal[1]].append(info)
            else:unresolved.append({**info,'message_expression':args[1]})
    records=[]
    for name,row in sorted(by_name.items(),key=lambda item:item[1]['value']):
        records.append({'id':row['value'],'id_hex':hex(row['value']),'name':name,'confidence':'SOURCE_SUPPORTED',
                        'declaration':reference('vega10_ppsmc.h',row['line']),'consumers':calls[name],
                        'consumption':'LEXICAL_DRIVER_CONSUMER' if calls[name] else 'HEADER_ONLY_IN_SELECTED_SOURCE_SET',
                        'semantics':semantics(name),'actual_firmware_support':'HARDWARE_VALIDATION_REQUIRED'})
    versions={r['name']:r['value'] for r in definitions(files['smu9_driver_if.h'],'') if r['name'] in ('SMU9_DRIVER_IF_VERSION','PPTABLE_V10_SMU_VERSION')}
    versions.update({r['name']:r['value'] for r in definitions(files['vega10_ppsmc.h'],'') if r['name']=='SMU_UCODE_VERSION'})
    responses=definitions(files['vega10_ppsmc.h'],'PPSMC_Result_')
    features=[{'name':r['name'][:-4],'bit':r['value'],'mask':1<<r['value'],
               'confidence':'UNKNOWN' if 'SPARE' in r['name'] else 'SOURCE_SUPPORTED','source':reference('smu9.h',r['line'])}
              for r in definitions(files['smu9.h'],'FEATURE_') if r['name'].endswith('_BIT') and 0<=r['value']<32]
    return {'schema':1,'scope':'OFFLINE_VERSION_MATCHED_SOURCE_ANALYSIS','kernel_commit':COMMIT,'versions':versions,
            'source_manifest':manifest,'commands':records,'responses':responses,'feature_bits':features,
            'feature_mask_namespace':'SMU9 firmware feature bits, distinct from the Linux amdgpu.ppfeaturemask policy namespace',
            'table_ids':[r for r in definitions(files['smu9_driver_if.h'],'TABLE_') if r['name']!='COUNT'],
            'dynamic_or_unresolved_calls':unresolved,'live_execution':'DISABLED','hardware_execution':'NOT_RUN',
            'transport':{'normal':{'message':'MP1_C2PMSG_66','parameter_and_readback':'MP1_C2PMSG_82','response':'MP1_C2PMSG_90'},
                         'pp_one_vf':{'message':'MP1_C2PMSG_101','parameter_and_readback':'MP1_C2PMSG_102','response':'MP1_C2PMSG_103'},
                         'request_sequence':['wait for previous nonzero response','clear response','write parameter if supplied','write message','wait for response','read returned argument when requested'],
                         'host_return_semantics':'smu9 send routines log response!=1 and return0; smumgr serializes with msg_lock and may still copy the argument',
                         'query_is_not_a_read_only_hardware_operation':True},
            'limitations':['Lexical source extraction is not C preprocessing or complete control-flow proof',
                          'Header-declared command does not establish on-card firmware admission',
                          'Board-safe operating ranges and requested-versus-applied behavior require physical evidence',
                          'Source search is bounded by source_manifest; no caller here does not prove a command unsupported']}


def load(path=INVENTORY):
    path=Path(path)
    value=json.loads(bounded_read(path,4*1024**2))
    if value.get('schema')!=1 or value.get('kernel_commit')!=COMMIT:raise ValueError('unsupported inventory revision')
    ids=[r['id'] for r in value['commands']]
    if len(ids)!=len(set(ids)):raise ValueError('duplicate command ID')
    return value


def word(value,bits):
    if type(value) is not int or not 0<=value<1<<bits:raise ValueError(f'uint{bits} word required')
    return value


def decode(message,parameter=None,response=None,returned_argument=None,*,driver_if=0xE,inventory=None):
    data=inventory or load();word(message,16)
    if type(driver_if) is not int or driver_if!=data['versions']['SMU9_DRIVER_IF_VERSION']:raise ValueError('driver-interface version mismatch; decode with the matching source inventory')
    for value in (parameter,response,returned_argument):
        if value is not None:word(value,32)
    command=next((r for r in data['commands'] if r['id']==message),None)
    result={'status':'PASS' if command else 'UNSUPPORTED','scope':'OFFLINE_WORD_DECODING','message':message,'command':command,
            'parameter':parameter,'response':response,'returned_argument':returned_argument,'hardware_execution':'NOT_RUN',
            'physical_execution_allowed':False,'hardware_applied_value':'UNKNOWN'}
    if response is not None:
        result['response_name']=next((r['name'] for r in data['responses'] if r['value']==response),'PENDING_OR_TIMEOUT_UNKNOWN' if response==0 else 'UNKNOWN')
    result['firmware_response_status']='NOT_RUN' if response is None else 'PASS' if response==1 else 'FAIL' if response in (0xfc,0xfd,0xfe,0xff) else 'UNKNOWN'
    if command and parameter is not None:
        info=command['semantics'];name=command['name']
        if 'abi_index_capacity' in info:
            result['index_within_abi_capacity']=parameter<info['abi_index_capacity']
            if not result['index_within_abi_capacity']:result['status']='FAIL'
        if name in ('EnableSmuFeatures','DisableSmuFeatures'):
            result['selected_features']=[r for r in data['feature_bits'] if parameter&r['mask']]
            if any(r['confidence']=='UNKNOWN' for r in result['selected_features']):result['status']='FAIL'
        elif name.startswith('TransferTable'):
            result['table']=next((r for r in data['table_ids'] if r['value']==parameter),None)
            if result['table'] is None:result['status']='FAIL'
        elif name=='RequestDisplayClockByFreq':
            result['packed_display_clock']={'frequency_MHz':parameter>>16,'selector':parameter&0xffff,
                                             'selector_name':{0:'DCEFCLK',1:'DISPCLK',2:'PIXCLK',3:'PHYCLK'}.get(parameter&0xffff,'UNKNOWN')}
            if parameter&0xffff>=4:result['status']='FAIL'
    return result


def download_source(row):
    """Bounded retries for transient origin throttling; digest checks stay mandatory."""
    from urllib.request import urlopen
    from urllib.error import HTTPError
    import time
    for attempt in range(3):
        try:
            with urlopen(row['url'],timeout=25) as reply:
                if reply.geturl()!=row['url']:raise ValueError('unexpected pinned source redirect')
                return reply.read(row['bytes']+1)
        except HTTPError as error:
            if error.code not in (429,500,502,503,504) or attempt==2:raise
            delay=error.headers.get('Retry-After','') if error.headers else ''
            time.sleep(min(10,int(delay)) if delay.isdecimal() else 2**(attempt+1))


def fetch_sources(directory):
    import os
    import shutil
    import tempfile
    from urllib.parse import urlsplit
    directory=Path(directory).absolute()
    if any(p.is_symlink() for p in (directory,*directory.parents)):raise ValueError('source cache cannot traverse symbolic links')
    spec=json.loads((HERE/'analysis/phase9/smu-source-lock.json').read_text())
    directory.mkdir(mode=0o700,parents=True,exist_ok=True)
    def verify(path,row):
        if path.is_symlink() or not path.is_file() or path.stat().st_size!=row['bytes'] or sha256(path.read_bytes()).hexdigest()!=row['sha256']:
            raise ValueError('pinned source bytes differ; existing cache preserved: '+row['file'])
    for row in spec['files']:
        p=directory/row['file']
        if p.exists() or p.is_symlink():verify(p,row);continue
        if shutil.disk_usage(directory).free<row['bytes']+16*1024**2:raise ValueError('source cache disk admission failed')
        u=urlsplit(row['url'])
        if u.scheme!='https' or u.hostname!='raw.githubusercontent.com' or '/'+COMMIT+'/' not in u.path:raise ValueError('pinned source origin required')
        with tempfile.TemporaryDirectory(dir=directory) as tmp:
            candidate=Path(tmp)/row['file']
            candidate.write_bytes(download_source(row))
            verify(candidate,row)
            try:os.link(candidate,p)
            except FileExistsError:verify(p,row)
    target=directory/'sources.json'
    if target.exists():
        if target.is_symlink() or json.loads(target.read_text())!=spec:raise ValueError('existing source manifest preserved; use a new cache')
    else:
        with target.open('x') as out:json.dump(spec,out,indent=2);out.write('\n')
    return {'status':'PASS','scope':'PINNED_SOURCE_ACQUISITION','files':len(spec['files']),'kernel_commit':COMMIT,'directory':str(directory),'hardware_execution':'NOT_RUN'}


def source_abi(directory,output,compiler='cc'):
    import shutil
    import subprocess
    directory=Path(directory).absolute();output=Path(output).absolute();data=generate(directory)
    repo=HERE.parent
    if output==repo or output.is_relative_to(repo) or output in repo.parents or any(p.is_symlink() for p in (output,*output.parents)):
        raise ValueError('new external build directory without symlink traversal required')
    cc=shutil.which(compiler)
    if cc is None:raise ValueError('CPU C compiler unavailable')
    output.mkdir(mode=0o700)
    text=(directory/'smu_helper.c').read_text();bodies=[]
    for name in ('convert_to_vid','convert_to_vddc'):
        f=next(r for r in csource.functions(text) if r['name']==name);bodies.append(text[f['start']:f['end']])
    prefix='#include <stdint.h>\n#include <stdbool.h>\n#include <stdio.h>\n#include "vega10_ppsmc.h"\n#include "smu9_driver_if.h"\n#define VOLTAGE_SCALE 4\n'
    # These are CPU numeric oracles, including out-of-domain values, never
    # proposed voltages or raw command requests for a physical device.
    values=[0,400,800,801,900,1200,1500,1550,65535]
    operations=[f'PPSMC_MSG_{r["name"]}' for r in data['commands']]
    operations += [f'(1U << FEATURE_{r["name"]}_BIT)' for r in data['feature_bits']]
    operations += [f'convert_to_vid({value})' for value in values]
    operations += [f'convert_to_vddc({value})' for value in range(256)]
    program=prefix+'\n'.join(bodies)+'\nint main(void) {\n'+''.join(f'printf("%u\\n", (unsigned)({op}));\n' for op in operations)+'return 0; }\n'
    source=output/'command-abi.c';binary=output/'command-abi';source.write_text(program)
    with (output/'compile.log').open('xb') as log:
        subprocess.run([cc,'-std=c11','-Wall','-Wextra','-Werror','-I',str(directory),str(source),'-o',str(binary)],
                       stdout=log,stderr=subprocess.STDOUT,check=True,timeout=60)
        subprocess.run([cc,'-std=c11','-Wall','-Wextra','-Werror','-I',str(directory),str(HERE/'analysis/phase9/check-avfs-abi.c'),'-o',str(output/'avfs-abi')],
                       stdout=log,stderr=subprocess.STDOUT,check=True,timeout=60)
    lines=subprocess.check_output([str(binary)],text=True,timeout=10).splitlines()
    expected=[r['id'] for r in data['commands']]+[r['mask'] for r in data['feature_bits']]
    expected += [int((6200-v*4)/25)&255 for v in values]
    expected += [int((6200-v*25)/4)&65535 for v in range(256)]
    if any(not v.isdecimal() for v in lines) or list(map(int,lines))!=expected:raise ValueError('compiled source constants or VID conversion disagree with the Python decoder')
    subprocess.run([str(output/'avfs-abi')],check=True,timeout=10)
    report={'status':'PASS','scope':'CPU_COMPILED_PINNED_SOURCE_ORACLE','kernel_commit':COMMIT,'command_ids_checked':len(data['commands']),
            'feature_masks_checked':len(data['feature_bits']),'vid_conversion_cases':len(values)+256,'smu_structures_checked':3,
            'compiler':subprocess.check_output([cc,'--version'],text=True,timeout=10).splitlines()[0],
            'program_sha256':sha256(program.encode()).hexdigest(),'binary_sha256':sha256(binary.read_bytes()).hexdigest(),
            'hardware_execution':'NOT_RUN','physical_write_authority':False,
            'voltage_warning':'Arithmetic wrap/sentinel cases are tested for source fidelity, not valid electrical settings'}
    (output/'result.json').write_text(json.dumps(report,indent=2)+'\n');return report


def main():
    parser=argparse.ArgumentParser(description=__doc__);sub=parser.add_subparsers(dest='action',required=True)
    sub.add_parser('inventory')
    build=sub.add_parser('generate');build.add_argument('sources',type=Path)
    acquire=sub.add_parser('fetch-sources');acquire.add_argument('directory',type=Path)
    oracle=sub.add_parser('source-abi');oracle.add_argument('sources',type=Path);oracle.add_argument('--output',type=Path,required=True)
    inspect=sub.add_parser('decode');inspect.add_argument('message',type=lambda v:int(v,0))
    for name in ('parameter','response','returned-argument'):inspect.add_argument('--'+name,type=lambda v:int(v,0))
    inspect.add_argument('--driver-if',type=lambda v:int(v,0),default=0xE)
    args=parser.parse_args()
    try:
        result=source_abi(args.sources,args.output) if args.action=='source-abi' else fetch_sources(args.directory) if args.action=='fetch-sources' else generate(args.sources) if args.action=='generate' else load() if args.action=='inventory' else decode(args.message,args.parameter,args.response,args.returned_argument,driver_if=args.driver_if)
        print(json.dumps(result,indent=2,allow_nan=False))
    except (OSError,ValueError,KeyError,TypeError) as error:parser.exit(2,f'SMU offline analysis: {error}\n')


if __name__=='__main__':main()
