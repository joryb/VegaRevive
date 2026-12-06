"""Read-only, per-BDF DRM connector and bounded EDID inventory.

No device nodes, debugfs endpoints, MMIO registers, mode-setting IOCTLs or
hot-plug triggers are opened. A connected status or valid EDID does not prove
link training, visible output or a firmware-path-to-physical-port mapping.
"""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import stat

BDF=re.compile(r'[0-9a-f]{4}:[0-9a-f]{2}:[01][0-9a-f]\.[0-7]')
EDID_SOURCE='https://github.com/torvalds/linux/blob/adc218676eef25575469234709c2d87185ca223a/include/drm/drm_edid.h'
IDENTITY=('vendor','device','subsystem_vendor','subsystem_device','revision','unique_id','vbios_version')


def read_file(path,limit):
    """Bounded regular sysfs attribute read, refusing final-component links."""
    if path.is_symlink():raise ValueError('attribute is a symlink')
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK|os.O_CLOEXEC)
    with os.fdopen(fd,'rb') as source:
        before=os.fstat(source.fileno())
        if not stat.S_ISREG(before.st_mode):raise ValueError('attribute is not a regular sysfs file')
        data=source.read(limit+1)
        if len(data)>limit:raise ValueError('attribute exceeds bounded read')
        after=os.fstat(source.fileno())
        if (before.st_dev,before.st_ino,before.st_size,before.st_mtime_ns)!=(after.st_dev,after.st_ino,after.st_size,after.st_mtime_ns):
            raise ValueError('attribute changed during collection')
    return data


def text(path,limit=4096):
    try:return read_file(path,limit).decode('ascii').strip(),None
    except (OSError,ValueError,UnicodeError) as error:return None,str(error)


def decode_edid(raw):
    if not isinstance(raw,bytes) or len(raw)>32768:raise ValueError('bounded EDID bytes required')
    if not raw:return {'status':'UNAVAILABLE','reason':'no EDID bytes exposed'}
    result={'status':'FAIL','bytes':len(raw),'sha256':sha256(raw).hexdigest(),'source':EDID_SOURCE,
            'physical_display_output':'NOT_RUN','firmware_path_mapping':'UNKNOWN'}
    if len(raw)<128 or len(raw)%128:return {**result,'reason':'EDID is truncated or not an integral block count'}
    if raw[:8]!=b'\x00\xff\xff\xff\xff\xff\xff\x00':return {**result,'reason':'EDID base header differs'}
    blocks=len(raw)//128;declared=raw[126]+1
    checks=[sum(raw[i*128:(i+1)*128])%256 for i in range(blocks)]
    result.update(blocks=blocks,declared_blocks=declared,block_checksum_remainders=checks)
    if declared!=blocks:return {**result,'reason':'EDID extension count and captured byte extent differ'}
    if any(checks):return {**result,'reason':'EDID checksum failure'}
    manufacturer=int.from_bytes(raw[8:10],'big');letters=[(manufacturer>>shift)&31 for shift in (10,5,0)]
    result.update(status='PASS',manufacturer=''.join(chr(64+n) for n in letters) if all(1<=n<=26 for n in letters) else 'UNKNOWN',
                  manufacturer_raw=manufacturer,product_id=int.from_bytes(raw[10:12],'little'),
                  serial_raw=int.from_bytes(raw[12:16],'little'),edid_version=[raw[18],raw[19]],
                  validation_scope='EDID header, exact block count and checksums only; not signal/link/pixel validation')
    return result


def collect(bdf,*,pci_root=None,drm_root=None):
    if not isinstance(bdf,str) or not BDF.fullmatch(bdf):raise ValueError('canonical PCI BDF required')
    pci_root=Path(pci_root or '/sys/bus/pci/devices');drm_root=Path(drm_root or '/sys/class/drm');device=pci_root/bdf
    result={'schema':1,'scope':'READ_ONLY_DRM_CONNECTOR_INVENTORY','bdf':bdf,'status':'BLOCKED','connectors':[],
            'hardware_execution':'NOT_RUN','physical_output':'NOT_RUN','link_training':'UNKNOWN','firmware_path_mapping':'UNKNOWN',
            'observation_atomicity':'individually read attributes with identity/status rereads; not an atomic hardware snapshot',
            'identity_binding':'PCI path and available sysfs identifiers; physical board qualification remains separate'}
    try:
        physical=device.resolve(strict=True)
        if physical.name!=bdf:raise ValueError('PCI path resolves to another device')
        identity={name:text(device/name)[0] for name in IDENTITY};result['identity']=identity
        if identity['vendor'] is None:raise ValueError('PCI vendor identity unavailable')
        if identity['vendor']!='0x1002' or identity['device'] not in ('0x6860','0x6861'):
            return {**result,'status':'UNSUPPORTED','reason':'outside MI25/WX9100 PCI identity scope'}
        cards=[p for p in (device/'drm').glob('card*') if re.fullmatch('card[0-9]+',p.name)]
        if len(cards)!=1:raise ValueError('one unambiguous DRM card per selected PCI device required')
        card=cards[0];global_card=drm_root/card.name;resolved_card=card.resolve(strict=True)
        if global_card.resolve(strict=True)!=resolved_card or (global_card/'device').resolve(strict=True)!=physical:
            raise ValueError('DRM card class entry or PCI back-pointer differs')
        if resolved_card.parent!=(device/'drm').resolve(strict=True):raise ValueError('DRM card is outside selected PCI subtree')
        result['drm_card']=card.name;seen=set();connector_ids=set()
        for entry in sorted(drm_root.glob(card.name+'-*')):
            resolved=entry.resolve(strict=True)
            if resolved.parent!=resolved_card or resolved.name!=entry.name or resolved in seen:
                raise ValueError('stale, duplicated or cross-device connector mapping')
            stamp=resolved.stat();seen.add(resolved);row={'name':entry.name,'source':str(entry),'status':'PASS','attributes':{},'unavailable':{}}
            for name in ('connector_id','status','enabled','dpms','modes'):
                value,error=text(resolved/name,16384 if name=='modes' else 4096)
                if error:row['unavailable'][name]=error
                elif name=='modes':row['attributes'][name]=value.splitlines() if value else []
                elif name=='status' and value not in ('connected','disconnected','unknown'):
                    raise ValueError('invalid DRM connector status encoding')
                else:row['attributes'][name]=value
            ident=row['attributes'].get('connector_id')
            if ident is not None:
                if not ident.isdecimal() or int(ident)<=0 or int(ident) in connector_ids:raise ValueError('invalid or duplicated DRM connector identity')
                connector_ids.add(int(ident))
            try:row['edid']=decode_edid(read_file(resolved/'edid',32768))
            except (OSError,ValueError) as error:row['edid']={'status':'UNAVAILABLE','reason':str(error)}
            if row['edid']['status']=='FAIL':row['status']='FAIL'
            if 'status' not in row['attributes'] or ident is None or (row['attributes'].get('status')=='connected' and row['edid']['status']=='UNAVAILABLE'):
                row['status']='BLOCKED'
            after=resolved.stat()
            if (entry.resolve(strict=True)!=resolved or (stamp.st_dev,stamp.st_ino)!=(after.st_dev,after.st_ino) or
                    text(resolved/'connector_id')[0]!=ident or text(resolved/'status')[0]!=row['attributes'].get('status')):
                raise ValueError('connector identity or connection state changed during collection')
            row.update(firmware_path_mapping='UNKNOWN',link_training='UNKNOWN',visible_pixels='NOT_RUN')
            result['connectors'].append(row)
        if device.resolve(strict=True)!=physical or global_card.resolve(strict=True)!=resolved_card or (global_card/'device').resolve(strict=True)!=physical:
            raise ValueError('PCI/DRM identity changed during collection')
        if {name:text(device/name)[0] for name in IDENTITY}!=identity:raise ValueError('selected PCI identity changed during collection')
        result.update(status='FAIL' if any(c['status']=='FAIL' for c in result['connectors']) else 'BLOCKED' if any(c['status']=='BLOCKED' for c in result['connectors']) else 'PASS',
                      connector_count=len(result['connectors']),display_runtime_status='CONNECTORS_EXPOSED' if result['connectors'] else 'NO_CONNECTORS_EXPOSED')
    except (OSError,ValueError) as error:result.update(status='BLOCKED',reason=str(error))
    return result


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('bdf');a=p.parse_args()
    try:
        result=collect(a.bdf);print(json.dumps(result,indent=2,sort_keys=True))
        if result['status']!='PASS':raise SystemExit(2)
    except (OSError,ValueError) as error:p.exit(2,f'Display inventory: {error}\n')


if __name__=='__main__':main()
