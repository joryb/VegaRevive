"""Bounded offline SetupAPI transaction parsing; installation is not GPU execution."""
from hashlib import sha256
import re

SOURCE='https://learn.microsoft.com/en-us/windows-hardware/drivers/install/format-of-a-text-log-section'
BODY_SOURCE='https://learn.microsoft.com/en-us/windows-hardware/drivers/install/format-of-a-text-log-section-body'
HEADER=re.compile(r'^\s*>>>\s*\[(.+)\]\s*$')
EXIT=re.compile(r'^\s*<<<\s*\[Exit\s+status(?::|\s*\()(.*?)\]?\s*$',re.I)
DEVICE=re.compile(r'PCI\\VEN_[0-9A-F]{4}&DEV_[0-9A-F]{4}(?:&[A-Z0-9_]+)*(?:\\[^\]\r\n]+)?',re.I)
KEY=re.compile(r'^\s*(?:!!!|!|\.)?\s*[a-z]{3}:\s*(HardwareID|InfName|Driver INF|InstallSec|ActualSec|Section|Rank|Driver Rank|DrvDate|Version|Driver Version|Signer Score|Status)\s*-\s*(.*?)\s*$',re.I)
MAX_BYTES=32*1024**2


def parse(raw, *, instance_id=None):
    if not isinstance(raw,bytes) or len(raw)>MAX_BYTES:raise ValueError('bounded SetupAPI log bytes required')
    if instance_id is not None and (not isinstance(instance_id,str) or not DEVICE.fullmatch(instance_id)):
        raise ValueError('complete PCI hardware/instance identifier required')
    if raw.startswith((b'\xff\xfe',b'\xfe\xff')):text=raw.decode('utf-16')
    else:text=raw.decode('utf-8-sig',errors='replace')
    if '\x00' in text:raise ValueError('unsupported NUL-bearing text encoding')
    transactions=[];current=None;outside=0
    def finish(last, reason=None):
        nonlocal current
        if current is None:return
        current['end_line']=last
        if reason:current['incomplete_reason']=reason
        elif current['section_start_raw'] is None:current['incomplete_reason']='section start marker missing'
        elif not current['section_end_seen']:current['incomplete_reason']='section end marker missing'
        current['complete']=current['section_start_raw'] is not None and current['section_end_seen'] and current['exit_status_raw'] is not None and reason is None
        status=(current['exit_status_raw'] or '').strip().upper()
        success=status in ('SUCCESS','0X00000000','0X0')
        current['installation_log_status']='PASS' if current['complete'] and success else 'FAIL' if current['complete'] else 'NOT_RUN'
        current['driver_initialization']='NOT_RUN';current['physical_gpu_execution']='NOT_RUN'
        current['observed_error_categories']=sorted({m[1].lower() for item in current['errors']
            if (m:=re.match(r'!!!\s+([a-z]{3}):',item['text'],re.I))})
        current['root_cause']='UNKNOWN; correlate logged transaction with current Device Manager and runtime evidence'
        transactions.append(current);current=None
    for number,line in enumerate(text.splitlines(),1):
        if len(line)>65536:raise ValueError('SetupAPI line exceeds limit')
        header=HEADER.fullmatch(line)
        if header:
            finish(number-1,'next section began before prior footer')
            if len(transactions)>=10000:raise ValueError('too many SetupAPI sections')
            title=header[1];device=DEVICE.search(title)
            current={'title':title,'instance_id':device[0].strip() if device else None,'start_line':number,
                     'section_start_raw':None,'section_end_raw':None,'section_end_seen':False,'exit_status_raw':None,
                     'driver_nodes':[],'errors':[],'warnings':[],'other_error_codes':[]}
            continue
        if current is None:outside+=1;continue
        if line.lstrip().startswith('>>>') and 'Section start' in line:current['section_start_raw']=line.strip()
        if line.lstrip().startswith('<<<') and 'Section end' in line:
            current['section_end_seen']=True;current['section_end_raw']=line.strip();continue
        if line.lstrip().startswith('<<<') and re.search(r'\[Exit\s+status',line,re.I):
            match=EXIT.fullmatch(line)
            if match:
                value=match[1].strip()
                # Numeric legacy syntax is [Exit Status(0x00000000)]. Modern
                # syntax is [Exit status: SUCCESS/FAILURE(0x...)].
                if value.endswith(')') and re.search(r'Exit\s+Status\s*\(',line,re.I):value=value[:-1]
                current['exit_status_raw']=value
                finish(number)
            continue
        severity='errors' if re.match(r'^\s*!!!',line) else 'warnings' if re.match(r'^\s*!(?![!])',line) else None
        if severity:
            current[severity].append({'line':number,'text':line.strip()})
            current['other_error_codes']=sorted(set(current['other_error_codes'])|set(re.findall(r'0x[0-9a-f]{8}',line,re.I)))
            if len(current[severity])>4096:raise ValueError('too many SetupAPI diagnostics')
        if re.search(r'(?:Created Driver Node|Found driver match|Driver Node:)',line,re.I):
            if len(current['driver_nodes'])>=4096:raise ValueError('too many SetupAPI driver nodes')
            current['driver_nodes'].append({'line':number,'fields':{}})
        match=KEY.fullmatch(line)
        if match:
            if not current['driver_nodes']:current['driver_nodes'].append({'line':number,'fields':{}})
            node=current['driver_nodes'][-1];key=match[1].lower().replace(' ','_');value=match[2]
            if len(node['fields'].get(key,[]))>=4096:raise ValueError('too many repeated SetupAPI driver fields')
            node['fields'].setdefault(key,[]).append({'line':number,'value':value})
            if key in ('rank','driver_rank') and re.fullmatch(r'(?:0x)?[0-9a-f]{8}',value,re.I):
                node['observed_rank']=int(value.removeprefix('0x').removeprefix('0X'),16)
            if key=='status' and value.casefold()=='selected':node['selected_in_log']=True
    finish(len(text.splitlines()),'end of file before complete footer')
    selected=[]
    for transaction in transactions:
        ident=transaction['instance_id']
        if instance_id is None or (ident is not None and ident.upper()==instance_id.upper()):selected.append(transaction)
    return {'schema':1,'scope':'OFFLINE_SETUPAPI_LOG_OBSERVATION','source_sha256':sha256(raw).hexdigest(),
            'bytes':len(raw),'sections_scanned':len(transactions),'sections_selected':len(selected),'outside_section_lines':outside,
            'replacement_characters':text.count('\ufffd'),
            'filter_instance_id':instance_id,'transactions':selected,'sources':[SOURCE,BODY_SOURCE],
            'physical_gpu_execution':'NOT_RUN','hardware_write_authority':False,
            'limitations':['Only whole-section exit status establishes logged installation result; interior errors can belong to rejected alternatives.',
                          'A successful installation transaction is not proof of device start, display output or compute correctness.',
                          'Timestamps are retained literally; timezone and clock accuracy are unknown.',
                          'Observed rank is retained as logged; no Windows rank is inferred from INF component count.',
                          'Transaction filter is exact, case-insensitive; no prefix match can mix two physical instances.']}
