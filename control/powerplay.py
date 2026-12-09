"""Read, preserve and preview a RAM PowerPlay table; physical uploads disabled.

Uses the existing Vega 10 decoder and dependency validation. These binary blobs
are sysfs research tables, never flashable ROMs or hardware operating limits.
"""
import argparse
from hashlib import sha256
import json
from pathlib import Path

from control.sysfs import ControlError,PCI_ROOT,device_at
from firmware.parser.rom import Region,common,decode_powerplay,RomError
from firmware.parser.layouts import SOURCES
from firmware.powerplay_edit import decoded_fields,proposed_raw,validate_relationships


def decode(raw):
    if not isinstance(raw,bytes) or not 86<=len(raw)<=65536:raise RomError('bounded standalone PowerPlay table required')
    if int.from_bytes(raw[:2],'little')!=len(raw) or raw[2:4]!=b'\x08\x01':raise RomError('exact table length and Vega10 revision 8.1 required')
    table=Region(raw,0,len(raw),'powerplayinfo',SOURCES['ppt']);common(table);decode_powerplay(table)
    report={**table.result(),'revision':[8,1]}
    return decoded_fields(raw,report)


def preview(raw,request):
    fields=decode(raw)
    if not isinstance(request,dict) or set(request)!={'source_sha256','fingerprint','edits'} or request['source_sha256']!=sha256(raw).hexdigest():
        raise RomError('exact original table hash and board fingerprint required')
    import re
    if not isinstance(request['fingerprint'],str) or not re.fullmatch('[0-9a-f]{64}',request['fingerprint']):raise RomError('physical board fingerprint required')
    edits=request['edits']
    if not isinstance(edits,list) or not 1<=len(edits)<=64:raise RomError('one to 64 named edits required')
    pending=bytearray(raw);changed=set();touched=set()
    for edit in edits:
        if not isinstance(edit,dict) or not {'path','expected_raw','value'}<=edit.keys() or edit.keys()-{'path','expected_raw','value','unit'}:
            raise RomError('named field, expected raw value and replacement required')
        name=edit['path'];field=fields.get(name)
        if not field or field['field_class'] not in ('frequency','power_tune_parameter'):raise RomError('only decoded clock/power fields permitted; no voltage or protection edits')
        if name in changed or type(edit['expected_raw']) is not int or edit['expected_raw']!=field['raw_value']:raise RomError('duplicate field or original-value mismatch')
        value=proposed_raw(edit,field);low,high=field['legal_encoding_range']
        if not low<=value<=high or value==field['raw_value']:raise RomError('unchanged or out-of-encoding-range edit')
        span=set(range(field['offset'],field['offset']+field['length']))
        if span&touched:raise RomError('overlapping field edit')
        touched|=span;changed.add(name)
        pending[field['offset']:field['offset']+field['length']]=value.to_bytes(field['length'],'little')
    candidate=bytes(pending);after=decode(candidate);validate_relationships(after,changed)
    if fields.keys()!=after.keys():raise RomError('table structure changed')
    changes=[{'offset':i,'before':a,'after':b} for i,(a,b) in enumerate(zip(raw,candidate)) if a!=b]
    restored=bytearray(candidate)
    for row in changes:restored[row['offset']]=row['before']
    if restored!=raw:raise RomError('byte-exact reversal failed')
    for key,value in fields.items():
        if key not in changed and after[key]['raw_value']!=value['raw_value']:raise RomError('unrequested field changed')
    report={'status':'EXPERIMENTAL','fingerprint':request['fingerprint'],'source_sha256':sha256(raw).hexdigest(),
            'candidate_sha256':sha256(candidate).hexdigest(),'atom_revision':[8,1],'bytes':len(raw),
            'changes':changes,'reverse':[{'offset':r['offset'],'before':r['after'],'after':r['before']} for r in reversed(changes)],
            'round_trip':'PASS','hardware_validation':'NOT_RUN','live_upload':'DISABLED',
            'approved_operating_limits':None,'flashable':False,
            'risk':'RAM upload can reset or hang a device and change electrical demand; reboot does not make it risk-free'}
    return candidate,report


def reverse(candidate, report):
    fields = decode(candidate)
    if (not isinstance(report, dict) or report.get('bytes') != len(candidate)
            or report.get('candidate_sha256') != sha256(candidate).hexdigest()):
        raise RomError('preview does not match the candidate table')
    changes = report.get('reverse')
    if not isinstance(changes, list) or not 1 <= len(changes) <= 256:
        raise RomError('one to 256 reverse byte edits required')
    restored = bytearray(candidate)
    previous = len(candidate)
    for change in changes:
        if not isinstance(change, dict) or set(change) != {'offset', 'before', 'after'}:
            raise RomError('invalid reverse byte edit')
        offset, before, after = (change[key] for key in ('offset', 'before', 'after'))
        if (any(type(value) is not int for value in (offset, before, after))
                or not 0 <= offset < previous or not 0 <= after <= 255 or before == after
                or candidate[offset] != before):
            raise RomError('reverse byte edits must match the candidate at strictly descending offsets')
        restored[offset] = after
        previous = offset
    original = bytes(restored)
    if sha256(original).hexdigest() != report.get('source_sha256'):
        raise RomError('restored table does not match the captured source hash')
    originals = decode(original)
    if originals.keys() != fields.keys():
        raise RomError('table structure changed')
    edits = [{'path': name, 'expected_raw': old['raw_value'], 'value': fields[name]['raw_value']}
             for name, old in originals.items() if old['raw_value'] != fields[name]['raw_value']]
    replayed, expected = preview(original, {'source_sha256': report['source_sha256'],
                                           'fingerprint': report.get('fingerprint'), 'edits': edits})
    if replayed != candidate or expected != report:
        raise RomError('manifest differs from the validated forward and reverse byte changes')
    return original


def capture(bdf,destination):
    from validation.stock import private_directory
    directory=Path(destination).absolute()
    if directory.exists() or directory.is_symlink():raise ControlError('new backup directory required; never overwrite original tables')
    private_directory(directory.parent)
    device=device_at(PCI_ROOT,bdf);fingerprint=device.fingerprint()
    with (device.path/'pp_table').open('rb') as stream:raw=stream.read(65537)
    fields=decode(raw)
    if device.fingerprint()!=fingerprint:raise ControlError('device identity changed during read')
    directory.mkdir(mode=0o700)
    with (directory/'original.bin').open('xb') as stream:stream.write(raw)
    metadata={'bdf':bdf,'fingerprint':fingerprint,'identity':device.evidence(),'sha256':sha256(raw).hexdigest(),
              'bytes':len(raw),'fields':fields,'live_upload':'DISABLED','hardware_validation':'NOT_RUN'}
    with (directory/'original.json').open('x') as stream:json.dump(metadata,stream,indent=2)
    return metadata


def main():
    parser=argparse.ArgumentParser(description=__doc__);sub=parser.add_subparsers(dest='action',required=True)
    p=sub.add_parser('capture');p.add_argument('bdf');p.add_argument('destination',type=Path)
    p=sub.add_parser('inspect');p.add_argument('table',type=Path)
    p=sub.add_parser('preview');p.add_argument('table',type=Path);p.add_argument('request',type=Path);p.add_argument('destination',type=Path)
    p=sub.add_parser('reverse',help='restore a preview to a new offline table')
    p.add_argument('table',type=Path);p.add_argument('manifest',type=Path);p.add_argument('destination',type=Path)
    sub.add_parser('apply',help='physical writes disabled in Phase12')
    args=parser.parse_args()
    try:
        if args.action=='apply':raise ControlError('live PowerPlay writes DISABLED: stock physical benchmarks and separate operator authorization required')
        if args.action=='capture':result=capture(args.bdf,args.destination)
        else:
            with args.table.open('rb') as stream:raw=stream.read(65537)
            if args.action=='inspect':result={'fields':decode(raw),'sha256':sha256(raw).hexdigest(),'hardware_validation':'NOT_RUN','live_upload':'DISABLED'}
            elif args.action=='reverse':
                from validation.stock import private_directory
                with args.manifest.open('rb') as stream:
                    data = stream.read(256 * 1024 + 1)
                if len(data) > 256 * 1024:
                    raise RomError('preview manifest exceeds 256 KiB')
                manifest = json.loads(data)
                restored = reverse(raw, manifest)
                private_directory(args.destination.absolute().parent)
                with args.destination.open('xb') as stream:
                    stream.write(restored)
                result = {'status': 'RESTORED_OFFLINE', 'sha256': sha256(restored).hexdigest(),
                          'path': str(args.destination), 'live_upload': 'DISABLED'}
            else:
                candidate,result=preview(raw,json.loads(args.request.read_text()))
                from validation.stock import private_directory
                private_directory(args.destination.absolute().parent)
                if args.destination.exists():raise ControlError('new preview directory required')
                args.destination.mkdir(mode=0o700)
                for name,data in [('original.bin',raw),('candidate.bin',candidate)]:
                    with (args.destination/name).open('xb') as stream:stream.write(data)
                with (args.destination/'preview.json').open('x') as stream:json.dump(result,stream,indent=2)
        print(json.dumps(result,indent=2))
    except (OSError,ValueError,ControlError,KeyError,TypeError) as exc:parser.exit(2,'RAM PowerPlay: '+str(exc)+'\n')


if __name__=='__main__':main()
