"""Hash-locked experimental TheRock development staging; no host installation."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import tarfile
import urllib.request
import zipfile
from .devel_metadata import URL,RESOLVED_URL,TOTAL
from .lab import LabError,ensure_outside_repo,hash_file

SHA256='153cfb92551f37f186f1960b94f4631eaf77079ef6fb81d07556a504cd4c622c'
TAR_BYTES=2957772800
NAME=URL.rsplit('/',1)[1]


def verify(path):
    if path.is_symlink() or not path.is_file() or path.stat().st_size!=TOTAL or hash_file(path)!=SHA256:raise LabError('development wheel differs from the reviewed original acquisition')


def fetch(cache):
    cache=ensure_outside_repo(Path(cache))
    if not cache.is_dir() or any(p.is_symlink() for p in (cache,*cache.parents)):raise LabError('existing external cache without symlink traversal required')
    target=cache/NAME
    if target.exists():verify(target);return target
    if shutil.disk_usage(cache).free<TOTAL+1024**3:raise LabError('development wheel cache reserve insufficient')
    # Publish only after the complete pinned digest check. Preserve a failed
    # acquisition as .partial evidence; never overwrite an unrelated file.
    temporary=cache/(NAME+'.partial')
    with urllib.request.urlopen(URL,timeout=60) as reply,temporary.open('xb') as stream:
        if reply.status!=200 or reply.geturl() not in {URL,RESOLVED_URL} or int(reply.headers.get('Content-Length','0'))!=TOTAL:raise LabError('original development wheel response differs')
        count=0
        while data:=reply.read(1024**2):
            count+=len(data)
            if count>TOTAL:raise LabError('development wheel oversized')
            stream.write(data)
    verify(temporary);os.link(temporary,target);temporary.unlink();return target


def extract_archive(stream,root):
    count=0;total=0;names=set()
    root=Path(root)
    if root.is_symlink() or not root.is_dir():raise LabError('existing nonsymlink extraction directory required')
    with tarfile.open(fileobj=stream,mode='r|') as archive:
        for member in archive:
            name=member.name;path=Path(name)
            if name in names or path.is_absolute() or '..' in path.parts or not path.parts or path.parts[0]!='_rocm_sdk_devel':raise LabError('unsafe/duplicate development archive member')
            if not (member.isfile() or member.isdir() or member.issym() or member.islnk()):raise LabError('unsupported development archive member type')
            target=root/path
            if target.is_symlink() or (target.exists() and not (member.isdir() and target.is_dir())):
                raise LabError('development extraction must not replace an existing destination')
            names.add(name);count+=1;total+=member.size
            if count>100000 or total>TAR_BYTES or member.size<0:raise LabError('development archive exceeds admitted budget')
            archive.extract(member,path=root,filter='data')
    return count,total


def stage(wheel,destination,base):
    verify(wheel);destination=ensure_outside_repo(destination);base=ensure_outside_repo(base)
    if destination.exists() or any(p.is_symlink() for p in (destination,*destination.parents)):raise LabError('new external development directory required')
    core=base/'_rocm_sdk_core';libraries=base/'_rocm_sdk_libraries'
    if not core.is_dir() or not libraries.is_dir():raise LabError('explicit existing matching TheRock site-packages base required')
    if shutil.disk_usage(destination.parent).free<TAR_BYTES+1024**3:raise LabError('development extraction reserve insufficient')
    # Inspect the matching base metadata, without importing/probing ROCm.
    versions=list(base.glob('rocm_sdk_core-10.1.0a20260823.dist-info/METADATA'))
    if len(versions)!=1:raise LabError('matching-date base distribution metadata required')
    destination.mkdir(mode=0o700)
    with zipfile.ZipFile(wheel) as archive:
        entry=archive.getinfo('rocm_sdk_devel/_devel.tar')
        if entry.file_size!=TAR_BYTES:raise LabError('nested archive size differs')
        with archive.open(entry) as stream:count,total=extract_archive(stream,destination)
    # The original CMake targets resolve runtime libraries from sibling package
    # directories. These explicit read dependencies preserve the existing base.
    for name in ('_rocm_sdk_core','_rocm_sdk_libraries'):(destination/name).symlink_to(base/name,target_is_directory=True)
    result={'schema':1,'status':'PASS','scope':'ISOLATED_DEVELOPMENT_STAGING','wheel_sha256':SHA256,
            'development_version':'10.1.0a20260823','source_base':str(base),'files':count,'extracted_member_bytes':total,
            'base_modified':False,'host_installation':False,'hardware_execution':'NOT_RUN',
            'dependencies':'Explicit read dependency on preserved TheRock core/libraries, not a portable finished distribution'}
    (destination/'STAGING.json').write_text(json.dumps(result,indent=2)+'\n');return result


def main():
    p=argparse.ArgumentParser(description=__doc__);sub=p.add_subparsers(dest='action',required=True)
    f=sub.add_parser('fetch');f.add_argument('cache',type=Path)
    s=sub.add_parser('stage');s.add_argument('wheel',type=Path);s.add_argument('destination',type=Path);s.add_argument('--base',required=True,type=Path)
    a=p.parse_args()
    try:
        result={'path':str(fetch(a.cache)),'sha256':SHA256} if a.action=='fetch' else stage(a.wheel,a.destination,a.base)
        print(json.dumps(result,indent=2))
    except (OSError,LabError,tarfile.TarError,zipfile.BadZipFile) as e:p.exit(2,f'HIP development stage: {e}\n')


if __name__=='__main__':main()
