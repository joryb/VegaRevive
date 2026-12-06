"""Offline Models-section eligibility and research priority, never Windows PnP rank."""
from copy import deepcopy
from datetime import datetime
import re
from .inf import PCI

DECORATION_SOURCE='https://learn.microsoft.com/en-us/windows-hardware/drivers/install/combining-platform-extensions-with-operating-system-versions'


def pci_id(value, *, compatible=False):
    generic=r'PCI\\(?:VEN_[0-9A-F]{4}(?:&DEV_[0-9A-F]{4})?(?:&CC_(?:[0-9A-F]{4}|[0-9A-F]{6}))?|CC_(?:[0-9A-F]{4}|[0-9A-F]{6}))'
    if not isinstance(value,str) or not (PCI.fullmatch(value) or compatible and re.fullmatch(generic,value,re.I)):
        raise ValueError('complete PCI hardware or supported compatible identifier required')
    value=value.upper();parts=value.split('&');keys=[v.split('_',1)[0] for v in parts]
    if len(keys)!=len(set(keys)):raise ValueError('duplicate PCI identifier components')
    expected={'PCI\\VEN':4,'DEV':4,'SUBSYS':8,'REV':2}
    for part in parts:
        name,_,digits=part.partition('_')
        if name in expected and not re.fullmatch('[0-9A-F]{'+str(expected[name])+'}',digits):raise ValueError('invalid PCI identifier field width')
        if name in ('CC','PCI\\CC') and not re.fullmatch(r'[0-9A-F]{4}|[0-9A-F]{6}',digits):raise ValueError('invalid PCI class-code width')
    return value


def os_spec(value):
    if not isinstance(value,dict) or set(value)!={'architecture','major','minor','build','product_type','suite_mask'}:
        raise ValueError('explicit native architecture and complete NT OS attributes required')
    if value['architecture'] not in ('amd64','x86','arm64','ia64'):raise ValueError('unsupported OS architecture')
    if any(type(value[k]) is not int or not 0<=value[k]<=0xffffffff for k in ('major','minor','build','product_type','suite_mask')):
        raise ValueError('bounded integer NT OS attributes required')
    if value['product_type'] not in (1,2,3):raise ValueError('Windows ProductType1/2/3 required')
    return value


def decoration(value,target):
    os_spec(target)
    match=re.fullmatch(r'nt(amd64|x86|arm64|ia64)?((?:\.(?:0x[0-9a-f]+|[0-9]*)){0,5})',value,re.I)
    if not match:return {'status':'UNKNOWN','reason':'unsupported TargetOSVersion encoding','raw':value}
    fields=match[2].split('.')[1:] if match[2] else []
    numbers=[int(v,16) if v.lower().startswith('0x') else int(v) if v else None for v in fields]
    numbers += [None]*(5-len(numbers));major,minor,product,suite,build=numbers
    arch=match[1].lower() if match[1] else None
    version=(major or 0,minor or 0);actual=(target['major'],target['minor']);reasons=[]
    if arch and arch!=target['architecture']:reasons.append('architecture mismatch')
    if actual<version:reasons.append('target OS below required NT version')
    if product is not None and product!=target['product_type']:reasons.append('ProductType mismatch')
    if suite is not None and target['suite_mask']&suite!=suite:reasons.append('SuiteMask mismatch')
    if actual==version and build is not None and target['build']<build:reasons.append('target build below minimum')
    return {'status':'INAPPLICABLE' if reasons else 'APPLICABLE','raw':value,'architecture':arch,'version':list(version),
            'product_type':product,'suite_mask':suite,'build_minimum':build,'reasons':reasons,
            'selection_key':[*version,build or 0,int(arch is not None)],'source':DECORATION_SOURCE}


def selected_sections(document,target):
    os_spec(target);groups=[]
    for ordinal,mfg in enumerate(document.get('manufacturers',[])):
        decorations=mfg.get('decorations',[]);base=mfg['base'].lower()
        if not decorations:
            groups.append({'manufacturer_row':ordinal,'status':'SOURCE_SUPPORTED','selected':[base],'evidence':[]});continue
        observed=[decoration(d,target) for d in decorations];applicable=[v for v in observed if v['status']=='APPLICABLE']
        restrictions={(v['product_type'],v['suite_mask']) for v in applicable}
        if any(v['status']=='UNKNOWN' for v in observed) or len(restrictions)>1:
            groups.append({'manufacturer_row':ordinal,'status':'UNKNOWN','selected':[],
                           'reason':'unresolved decoration or mixed ProductType/SuiteMask precedence; use Windows SetupAPI','evidence':observed});continue
        if not applicable:
            groups.append({'manufacturer_row':ordinal,'status':'INAPPLICABLE','selected':[],'evidence':observed});continue
        key=max(v['selection_key'] for v in applicable)
        winners=[base+'.'+v['raw'].lower() for v in applicable if v['selection_key']==key]
        groups.append({'manufacturer_row':ordinal,'status':'SOURCE_SUPPORTED','selected':sorted(set(winners)),'evidence':observed})
    return {'scope':'OFFLINE_MODELS_SECTION_SELECTION','target':target,'groups':groups,
            'selected_sections':sorted({name for g in groups for name in g['selected']}),
            'unresolved':any(g['status']=='UNKNOWN' for g in groups),'windows_driver_initialization':'NOT_RUN'}


def document_models(report):
    """Reuse retained historical summaries without claiming a full INF inventory."""
    docs=deepcopy(report.get('infs',[]))
    for doc in docs:
        if 'models' in doc:doc['model_coverage']='FULL_PARSED_ACTIVE_MODELS';continue
        matches=[row for values in report.get('matches',{}).values() for row in values if row.get('inf')==doc['path']]
        unique={}
        for row in matches:unique[(row['section'],row['line'],tuple(row['hardware_ids']))]=row
        doc['models']=list(unique.values());doc['model_coverage']='RECORDED_QUERY_MATCHES_ONLY'
    return docs


def signature_binding(document,report,observations):
    matches=[]
    for item in observations:
        if document.get('sha256')!=item.get('inf_sha256'):continue
        if not any(c.get('sha256')==item.get('catalog_sha256') for c in report.get('catalogs',[])):continue
        names={name.rsplit('/',1)[-1].casefold() for name in document.get('catalogs',{}).values()}
        cats=[c for c in report.get('catalogs',[]) if c.get('sha256')==item.get('catalog_sha256') and c.get('path','').rsplit('/',1)[-1].casefold() in names]
        if not cats:continue
        if (item.get('inf_catalog_membership',{}).get('status')=='PASS' and item.get('inf_catalog_membership',{}).get('exit_code')==0
                and item.get('catalog_kernel_policy',{}).get('status')=='PASS' and item.get('catalog_kernel_policy',{}).get('exit_code')==0):
            matches.append({'scope':'IMPORTED_PRIOR_WINDOWS_POLICY_OBSERVATION','inf_sha256':item['inf_sha256'],
                            'catalog_sha256':item['catalog_sha256'],'observed_os':item.get('os'),
                            'fresh_target_policy_verification':'NOT_RUN'})
    return {'status':'PRIOR_OBSERVATION_BOUND' if matches else 'NOT_RUN','observations':matches,
            'trust_warning':'Imported evidence does not verify signatures on this target and grants no installation or hardware authority.'}


def rank(candidates,identity,target,signature_observations=()):
    os_spec(target)
    if not isinstance(identity,dict) or set(identity)!={'hardware_ids','compatible_ids'}:raise ValueError('captured ordered HardwareIds and CompatibleIds required')
    ids={}
    for kind in ('hardware_ids','compatible_ids'):
        values=identity[kind]
        if not isinstance(values,list) or len(values)>64 or any(not isinstance(v,str) for v in values):raise ValueError('bounded ordered PCI identifiers required')
        ids[kind]=[pci_id(v,compatible=kind=='compatible_ids') for v in values]
        if len(ids[kind])!=len(set(ids[kind])):raise ValueError('ambiguous duplicate captured identifier')
    if not ids['hardware_ids']:raise ValueError('at least one captured HardwareId required')
    rows=[]
    for candidate in candidates:
        report=candidate['report'];name=candidate['id'];found=[];unresolved=False
        for doc in document_models(report):
            selection=selected_sections(doc,target);unresolved|=selection['unresolved']
            signature=signature_binding(doc,report,signature_observations)
            for model in doc['models']:
                if model['section'].lower() not in selection['selected_sections']:continue
                for hardware in model['hardware_ids']:
                    hardware=pci_id(hardware)
                    for kind in ('hardware_ids','compatible_ids'):
                        if hardware in ids[kind]:
                            found.append({'inf':doc['path'],'inf_sha256':doc.get('sha256'),'section':model['section'],
                                          'install_section':model['install_section'],'line':model['line'],'description':model.get('description'),
                                          'matched_id':hardware,'captured_list':kind,'captured_position':ids[kind].index(hardware),
                                          'signature':signature,'driverver':doc.get('version',{}).get('driverver'),
                                          'model_coverage':doc['model_coverage'],'section_selection':selection})
        # This is a research queue, not an emulation of the signing/feature/
        # identifier score used by Windows. Actual rank comes from SetupAPI.
        matching=bool(found)
        date=datetime.min
        version=()
        for match in found:
            try:
                d,v=match['driverver'].split(',',1);parsed=datetime.strptime(d.strip(),'%m/%d/%Y');ver=tuple(int(i) for i in v.strip().split('.'))
                if (parsed,ver)>(date,version):date,version=parsed,ver
            except (ValueError,TypeError,AttributeError):pass
        prior=any(v['signature']['status']=='PRIOR_OBSERVATION_BOUND' for v in found)
        rows.append({'id':name,'package_sha256':report.get('source_sha256'),'publisher_os':candidate.get('publisher_os','UNKNOWN'),
                     'status':'METADATA_MATCH_REQUIRES_HARDWARE' if matching else 'UNKNOWN_SECTION_SELECTION' if unresolved else 'NO_RECORDED_MATCH',
                     'matches':found,'prior_signature_bound':prior,'driver_initialization':'NOT_RUN','physical_gpu_execution':'NOT_RUN',
                     '_sort':(int(matching),int(prior),date.toordinal(),version)})
    rows.sort(key=lambda r:(r['_sort'],r['id']),reverse=True)
    for number,row in enumerate(rows,1):row.pop('_sort');row['research_priority']=number
    matches=[r['id'] for r in rows if r['matches']]
    return {'schema':1,'scope':'OFFLINE_DRIVER_RESEARCH_PRIORITY','identity':identity,'target':target,'candidates':rows,
            'exact_metadata_candidate_ids':matches,'trial_decision':'SOURCE_METADATA_CANDIDATE_ONLY' if matches else 'BLOCKED_NO_RECORDED_MATCH',
            'windows_pnp_rank':'NOT_RUN; observed SetupAPI rank is authoritative','installation_authority':False,
            'hardware_write_authority':False,'physical_gpu_execution':'NOT_RUN','source':DECORATION_SOURCE}


def known(identity,target):
    """Rank retained original-package evidence; never download a package implicitly."""
    import json
    from pathlib import Path
    root=Path(__file__).resolve().parents[2]
    lock=json.loads((root/'drivers/windows/historical-lock.json').read_text())
    research=root/'drivers/windows/research-manifest.json'
    if research.is_file():lock['packages']+=json.loads(research.read_text())['packages']
    candidates=[];signature_records=[];signature_paths=[]
    for row in lock['packages']:
        path=root/row['report'] if 'report' in row else root/'benchmarks/phase6'/f"{row['id']}.json"
        if path.is_file():
            if 'report_sha256' in row:
                from hashlib import sha256
                if sha256(path.read_bytes()).hexdigest()!=row['report_sha256']:raise ValueError('research report digest differs from acquisition lock')
            report=json.loads(path.read_text())
            if report['source_sha256']!=row['package_sha256']:raise ValueError('historical source digest differs from acquisition lock')
            candidates.append({'id':row['id'],'publisher_os':row['publisher_os'],'report':report})
            for record in row.get('signature_evidence',[]):
                from hashlib import sha256
                selected=root/record['path'];evidence_path=selected.resolve()
                if not evidence_path.is_relative_to(root) or selected.is_symlink() or evidence_path.stat().st_size>1024**2:raise ValueError('bounded repository signature receipt required')
                raw=evidence_path.read_bytes()
                if sha256(raw).hexdigest()!=record['sha256']:raise ValueError('signature receipt differs from the reviewed observation')
                signature_records.append(json.loads(raw));signature_paths.append(record['path'])
    modern=json.loads((root/'drivers/windows/candidates.json').read_text())
    for row in modern['candidates']:
        report={'source_sha256':row['package_sha256'],'matches':row['matches'],'catalogs':row.get('catalogs',[]),'infs':[]}
        for d in row['inf_findings']:
            report['infs'].append({'path':d['path'],'sha256':d.get('sha256'),'version':d['metadata'],
                                  'models':d['models'],'manufacturers':d['manufacturers'],
                                  'catalogs':{k:v for k,v in d['metadata'].items() if k.startswith('catalogfile')}})
        candidates.append({'id':row['id'],'publisher_os':row.get('publisher_scope','UNKNOWN'),'report':report})
    evidence=json.loads((root/'benchmarks/phase6/windows-catalog.json').read_text())
    output=rank(candidates,identity,target,[evidence,*signature_records])
    output['historical_signature_evidence']='benchmarks/phase6/windows-catalog.json'
    output['additional_signature_evidence']=signature_paths
    output['selection_boundary']='Only retained original package inventories are ranked; not an exhaustive search of AMD/OEM/Catalog releases.'
    return output


def captured(document,instance_id):
    if not isinstance(instance_id,str) or not 1<=len(instance_id)<=512:raise ValueError('exact captured instance identifier required')
    rows=[r for r in document.get('devices',[]) if r.get('instance_id','').upper()==instance_id.upper()]
    if len(rows)!=1:raise ValueError('requested Windows instance absent or ambiguous')
    row=rows[0]
    if not isinstance(row.get('hardware_ids'),list) or not isinstance(row.get('compatible_ids'),list):
        raise ValueError('both device HardwareIds and CompatibleIds must have been collected')
    return {'hardware_ids':row['hardware_ids'],'compatible_ids':row['compatible_ids']},os_spec(document['os_target'])
