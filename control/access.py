"""Read-only PCI/DRM/character-device binding. No device is opened or exercised."""
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import stat

PCI=Path('/sys/bus/pci/devices');DRM=Path('/sys/class/drm');CHAR=Path('/sys/dev/char')
DEV=Path('/dev/dri');KFD=Path('/dev/kfd');KFD_SYS=Path('/sys/class/kfd/kfd/dev')
IDENTITY=('vendor','device','subsystem_vendor','subsystem_device','revision','unique_id','vbios_version')


def read(path):
    try:return path.read_text()[:65536].strip()
    except (OSError,UnicodeError):return None


def permissions(path):
    try:return os.access(path,os.R_OK|os.W_OK,effective_ids=True)
    except (TypeError,NotImplementedError):return os.access(path,os.R_OK|os.W_OK)


def character(path, expected, *, stat_fn=None, access_fn=None):
    stat_fn=stat_fn or os.stat;access_fn=access_fn or permissions
    result={'path':str(path),'status':'BLOCKED','reasons':[]}
    try:
        if path.is_symlink():raise ValueError('device node is a symbolic link')
        first=stat_fn(path)
        if not stat.S_ISCHR(first.st_mode):raise ValueError('not a character device')
        if not expected or not re.fullmatch(r'[0-9]{1,6}:[0-9]{1,6}',expected):raise ValueError('sysfs device number is missing')
        major,minor=map(int,expected.split(':'))
        if (os.major(first.st_rdev),os.minor(first.st_rdev))!=(major,minor):raise ValueError('device number differs from sysfs')
        allowed=bool(access_fn(path))
        second=stat_fn(path)
        keys=('st_dev','st_ino','st_rdev','st_mode','st_uid','st_gid')
        if tuple(getattr(first,k,None) for k in keys)!=tuple(getattr(second,k,None) for k in keys):raise ValueError('device node or permissions changed during inspection')
        if not access_fn(path):allowed=False
        result.update(major=major,minor=minor,read_write=allowed,node_identity=[first.st_dev,first.st_ino,first.st_rdev])
        if not allowed:raise PermissionError('effective read/write access denied')
        result['status']='PASS'
    except (OSError,ValueError) as exc:result['reasons'].append(str(exc))
    return result


def inspect_kfd(path=None,sysfs=None,**kwargs):
    return character(Path(path or KFD),read(Path(sysfs or KFD_SYS)),**kwargs)


def inspect_device(bdf, *, pci_root=None,drm_root=None,dev_root=None,char_root=None,kfd=None,stat_fn=None,access_fn=None):
    pci_root=Path(pci_root or PCI);drm_root=Path(drm_root or DRM);dev_root=Path(dev_root or DEV);char_root=Path(char_root or CHAR)
    result={'bdf':bdf,'status':'BLOCKED','render':{'status':'BLOCKED','reasons':[]},'kfd':kfd if kfd is not None else inspect_kfd(stat_fn=stat_fn,access_fn=access_fn)}
    try:
        if not isinstance(bdf,str) or not re.fullmatch(r'[0-9a-f]{4}:[0-9a-f]{2}:[01][0-9a-f]\.[0-7]',bdf):raise ValueError('canonical PCI address required')
        device=pci_root/bdf;resolved=device.resolve(strict=True)
        if resolved.name!=bdf:raise ValueError('PCI path resolves to a different device')
        identity={key:read(device/key) for key in IDENTITY};result['identity']=identity
        if identity['vendor']!='0x1002':
            result['status']='UNSUPPORTED';raise ValueError('not an AMD adapter')
        entries=list((device/'drm').glob('renderD*'))
        if len(entries)!=1 or not re.fullmatch(r'renderD[0-9]+',entries[0].name):raise ValueError('one unambiguous per-device render node required')
        entry=entries[0];global_entry=drm_root/entry.name
        if global_entry.resolve(strict=True)!=entry.resolve(strict=True):raise ValueError('PCI and DRM class entries differ')
        if (global_entry/'device').resolve(strict=True)!=resolved:raise ValueError('render node belongs to another PCI device')
        number=read(entry/'dev')
        if not number or (char_root/number).resolve(strict=True)!=entry.resolve(strict=True):raise ValueError('sysfs character-device mapping is stale or mismatched')
        node=character(dev_root/entry.name,number,stat_fn=stat_fn,access_fn=access_fn)
        if device.resolve(strict=True)!=resolved or {key:read(device/key) for key in IDENTITY}!=identity:
            raise ValueError('device identity changed during inspection')
        result.update(render=node,status='ACCESSIBLE' if node['status']=='PASS' else 'BLOCKED',
                      identity_digest=sha256(json.dumps(identity,sort_keys=True).encode()).hexdigest())
    except (OSError,ValueError) as exc:
        result['render']['reasons'].append(str(exc))
    return result


def matches(gpu, observed):
    if not isinstance(observed,dict) or observed.get('bdf')!=gpu.get('identity',{}).get('bdf'):
        return False
    expected=gpu['identity'];actual=observed.get('identity',{})
    return all(actual.get(key)==expected.get(key) for key in IDENTITY)


def accessible(gpu, *, hip=False):
    observed=gpu.get('access',{})
    return (matches(gpu,observed) and observed.get('status')=='ACCESSIBLE' and
            observed.get('render',{}).get('status')=='PASS' and
            (not hip or observed.get('kfd',{}).get('status')=='PASS'))


def kfd_architecture(gpu, topology=Path('/sys/class/kfd/kfd/topology/nodes')):
    """Read the architecture from the KFD node bound to this PCI/render pair."""
    identity = gpu['identity']
    match = re.fullmatch(r'([0-9a-f]{4}):([0-9a-f]{2}):([01][0-9a-f])\.([0-7])', identity['bdf'])
    if not match:
        raise ValueError('canonical PCI address required for KFD architecture discovery')
    domain, bus, slot, function = (int(part, 16) for part in match.groups())
    expected = {'domain': domain, 'location_id': bus << 8 | slot << 3 | function,
                'vendor_id': int(identity['vendor'], 16), 'device_id': int(identity['device'], 16),
                'drm_render_minor': gpu['access']['render']['minor']}
    matches = []
    for path in topology.glob('[0-9]*/properties'):
        fields = dict(line.split() for line in (read(path) or '').splitlines() if len(line.split()) == 2)
        try:
            if all(int(fields[key]) == value for key, value in expected.items()):
                matches.append(int(fields['gfx_target_version']))
        except (KeyError, ValueError):
            continue
    if len(matches) != 1:
        raise ValueError(f'KFD topology does not identify exactly one architecture for {identity["bdf"]}')
    major, trailing = divmod(matches[0], 10000)
    minor, stepping = divmod(trailing, 100)
    if not 1 <= major <= 99 or minor > 15 or stepping > 15:
        raise ValueError('invalid KFD graphics target version')
    return f'gfx{major}{minor:x}{stepping:x}'


def main():
    import argparse
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('bdf');parser.add_argument('--hip',action='store_true',help='also require independently accessible KFD')
    args=parser.parse_args();observed=inspect_device(args.bdf)
    passed=observed['status']=='ACCESSIBLE' and (not args.hip or observed['kfd']['status']=='PASS')
    print(json.dumps({'status':'PASS' if passed else 'BLOCKED','scope':'READ_ONLY_CHARACTER_DEVICE_ACCESS',
                      'gpu_execution':'NOT_RUN','require_kfd':args.hip,'device':observed},indent=2))
    if not passed:raise SystemExit(2)


if __name__=='__main__':main()
