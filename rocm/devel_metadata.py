"""Inspect the pinned TheRock development wheel's bounded ZIP metadata only.

No package installation, execution or full package acquisition. Metadata is a
storage estimate, never a cryptographic package-integrity approval.
"""
import argparse
from hashlib import sha256
import json
from pathlib import PurePosixPath
import struct
import urllib.request

URL='https://nightly.repo.amd.com/rocm/whl-next/rocm-sdk-devel/rocm_sdk_devel-10.1.0a20260823-py3-none-linux_x86_64.whl'
RESOLVED_URL=URL.replace('/rocm/whl-next/','/rocm/core/whl-next/')
TOTAL=611346229
MAX_CENTRAL=2*1024**2


def central_entries(data):
    if len(data)>MAX_CENTRAL:raise ValueError('central directory exceeds metadata budget')
    entries=[];offset=0;seen=set()
    while offset<len(data):
        if len(data)-offset<46:raise ValueError('truncated central record')
        h=struct.unpack_from('<4s6H3I5H2I',data,offset)
        if h[0]!=b'PK\x01\x02' or h[3]&1 or h[13]:raise ValueError('unsupported signature, encryption or split archive')
        end=offset+46+h[10]+h[11]+h[12]
        if end>len(data):raise ValueError('central record length exceeds bounds')
        name=data[offset+46:offset+46+h[10]].decode('utf-8');path=PurePosixPath(name)
        if name in seen or not name or path.is_absolute() or '..' in path.parts or '\\' in name:raise ValueError('duplicate or unsafe member path')
        seen.add(name);extra=data[offset+46+h[10]:offset+46+h[10]+h[11]]
        uncompressed,compressed,local=h[9],h[8],h[16];extended=None;j=0
        while j<len(extra):
            if len(extra)-j<4:raise ValueError('truncated extra record')
            key,size=struct.unpack_from('<HH',extra,j);j+=4
            if j+size>len(extra):raise ValueError('extra record exceeds bounds')
            if key==1:
                if extended is not None:raise ValueError('duplicate ZIP64 sizes')
                extended=extra[j:j+size]
            j+=size
        values=[uncompressed,compressed,local];k=0
        for i,v in enumerate(values):
            if v==0xffffffff:
                if extended is None or k+8>len(extended):raise ValueError('missing ZIP64 size')
                values[i]=struct.unpack_from('<Q',extended,k)[0];k+=8
        uncompressed,compressed,local=values
        if local+compressed>TOTAL or uncompressed>16*1024**3:raise ValueError('unbounded member size/offset')
        entries.append({'path':name,'compressed_bytes':compressed,'uncompressed_bytes':uncompressed,
                        'compression_method':h[4],'crc32':f'{h[7]:08x}','local_header_offset':local})
        offset=end
    return entries


def ranged(start,end):
    if not 0<=start<=end<TOTAL or end-start+1>MAX_CENTRAL:raise ValueError('bounded absolute range required')
    request=urllib.request.Request(URL,headers={'Range':f'bytes={start}-{end}','Accept-Encoding':'identity'})
    with urllib.request.urlopen(request,timeout=45) as reply:
        if reply.geturl() not in {URL,RESOLVED_URL} or reply.status!=206 or reply.headers.get('Content-Range')!=f'bytes {start}-{end}/{TOTAL}':raise ValueError('server did not honor the exact pinned bounded range')
        data=reply.read(end-start+2)
    if len(data)!=end-start+1:raise ValueError('range length differs')
    return data


def inspect():
    tail=ranged(TOTAL-65557,TOTAL-1);position=tail.rfind(b'PK\x05\x06')
    if position<0 or position+22>len(tail):raise ValueError('end-of-central record missing')
    h=struct.unpack_from('<4s4H2IH',tail,position)
    if h[1] or h[2] or h[3]!=h[4] or h[3]==65535 or position+22+h[7]!=len(tail):raise ValueError('unsupported split, ZIP64 directory or trailing record')
    if h[5]>MAX_CENTRAL or h[6]+h[5]!=TOTAL-len(tail)+position:raise ValueError('invalid central bounds')
    directory=ranged(h[6],h[6]+h[5]-1);rows=central_entries(directory)
    if len(rows)!=h[4]:raise ValueError('central entry count differs')
    return {'schema':1,'status':'PASS','scope':'HTTP_RANGE_ZIP_CENTRAL_DIRECTORY_ONLY','url':URL,'permitted_resolved_url':RESOLVED_URL,
            'package_bytes':TOTAL,'metadata_download_bytes':len(tail)+len(directory),'central_sha256':sha256(directory).hexdigest(),
            'uncompressed_zip_member_bytes':sum(r['uncompressed_bytes'] for r in rows),'entries':rows,
            'package_sha256':None,'package_integrity':'NOT_VERIFIED','full_download':'NOT_RUN','installation':'NOT_RUN',
            'hardware_execution':'NOT_RUN','limitations':['Nested tar expansion requires additional storage beyond these ZIP member sizes',
                                                         'No usable development environment or package-integrity claim follows from metadata']}


def main():
    p=argparse.ArgumentParser(description=__doc__);p.parse_args()
    try:print(json.dumps(inspect(),indent=2))
    except (OSError,ValueError,struct.error) as e:p.exit(2,f'Development wheel metadata: {e}\n')


if __name__=='__main__':main()
