"""Read-only public Docker Hub manifest/config inspection; never pulls layers.

Anonymous pull tokens stay in memory. Inspection does not execute image code,
consult a local Docker daemon, read registry credentials or qualify hardware.
"""
import argparse
from contextlib import contextmanager
import gzip
from hashlib import sha256
import json
import os
from pathlib import Path,PurePosixPath
import re
import shutil
import tarfile
import tempfile
from urllib.request import Request,build_opener,HTTPRedirectHandler
from urllib.parse import urlencode,urlsplit

DIGEST=re.compile(r'sha256:[a-f0-9]{64}')
ACCEPT=', '.join(['application/vnd.oci.image.index.v1+json','application/vnd.docker.distribution.manifest.list.v2+json',
 'application/vnd.oci.image.manifest.v1+json','application/vnd.docker.distribution.manifest.v2+json'])
MAX_METADATA=8*1024**2
MAX_EXPANDED=2*1024**3
RESERVE=2*1024**3


class BoundedTarInfo(tarfile.TarInfo):
    """Reject extension-header allocations before tarfile reads their bodies."""
    def _proc_pax(self,archive):
        if self.size>archive.vega_max_metadata:raise ValueError('layer PAX metadata exceeds resource bound')
        return self._extension(archive,super()._proc_pax)

    def _proc_gnulong(self,archive):
        if self.size>4096:raise ValueError('layer GNU longname exceeds resource bound')
        return self._extension(archive,super()._proc_gnulong)

    def _extension(self,archive,process):
        depth=getattr(archive,'vega_extension_depth',0)
        if depth>=16:raise ValueError('nested layer extension headers exceed resource bound')
        archive.vega_extension_depth=depth+1
        try:return process(archive)
        finally:archive.vega_extension_depth=depth

    def _proc_sparse(self,archive):
        raise ValueError('sparse layer entries are unsupported for selective analysis')

    def _proc_gnusparse_00(self,*args):
        raise ValueError('sparse layer entries are unsupported for selective analysis')

    def _proc_gnusparse_01(self,*args):
        raise ValueError('sparse layer entries are unsupported for selective analysis')

    def _proc_gnusparse_10(self,*args):
        # GNU sparse 1.0 stores an attacker-sized map outside the PAX header.
        # Reject before tarfile accumulates that map in a Python list.
        raise ValueError('sparse layer entries are unsupported for selective analysis')


class ExpandedReader:
    """Count every expanded tar byte, including metadata and skipped payloads."""
    def __init__(self,stream,limit=MAX_EXPANDED):self.stream=stream;self.total=0;self.limit=limit

    def read(self,size):
        if size<0 or size>self.limit-self.total:raise ValueError('layer expanded stream exceeds resource bound')
        raw=self.stream.read(size);self.total+=len(raw)
        if self.total>self.limit:raise ValueError('layer expanded stream exceeds resource bound')
        return raw


@contextmanager
def safe_members(blob,*,max_expanded=MAX_EXPANDED,max_member=512*1024**2,max_metadata=64*1024):
    """Yield a bounded streaming iterator of (TarFile, TarInfo), without extraction.

    Use ``with safe_members(blob) as members:``. Consume each selected regular
    member using archive.extractfile(item) before advancing. Never call extract.
    Limits cover unselected bodies and extension records too. This deliberately
    rejects sparse layers and oversized members rather than assembling a rootfs.
    """
    for limit in (max_expanded,max_member,max_metadata):
        if type(limit) is not int or limit<=0:raise ValueError('positive integer tar budgets required')
    # TarFile consumes its first header during construction. Set the metadata
    # budget on a local subclass before open, not afterwards.
    class Archive(tarfile.TarFile):vega_max_metadata=max_metadata
    def members(archive):
        seen=set()
        for index,item in enumerate(archive):
            name=item.name
            if name.startswith('./'):name=name[2:]
            path=PurePosixPath(name)
            key=path.as_posix()
            if index>=50000 or not name or '\\' in name or path.is_absolute() or '..' in path.parts or key in seen:
                raise ValueError('unsafe layer path/count/duplicate')
            seen.add(key)
            if item.size<0 or item.size>max_member or item.sparse is not None or any(k.startswith('GNU.sparse') for k in item.pax_headers):
                raise ValueError('layer member budget exceeded or sparse payload unsupported')
            yield archive,item
    with Path(blob).open('rb') as compressed:
        magic=compressed.read(2);compressed.seek(0)
        stream=gzip.GzipFile(fileobj=compressed) if magic==b'\x1f\x8b' else compressed
        try:
            with Archive.open(fileobj=ExpandedReader(stream,max_expanded),mode='r|',tarinfo=BoundedTarInfo) as archive:
                yield members(archive)
        finally:
            if stream is not compressed:stream.close()


class SecureRedirect(HTTPRedirectHandler):
    def redirect_request(self,req,fp,code,msg,headers,newurl):
        if urlsplit(newurl).scheme!='https':raise ValueError('HTTPS registry redirect required')
        redirected=super().redirect_request(req,fp,code,msg,headers,newurl)
        if redirected and urlsplit(req.full_url).netloc!=urlsplit(newurl).netloc:
            redirected.remove_header('Authorization')
        return redirected


def request(url,headers=None):
    if urlsplit(url).scheme!='https':raise ValueError('HTTPS metadata required')
    req=Request(url,headers={'User-Agent':'VegaRevive-OCI-audit/0.11',**(headers or {})})
    with build_opener(SecureRedirect()).open(req,timeout=45) as reply:
        raw=reply.read(MAX_METADATA+1)
        if len(raw)>MAX_METADATA:raise ValueError('registry metadata exceeds bound')
        return raw,dict(reply.headers)


def descriptor(row):
    if not isinstance(row,dict) or not isinstance(row.get('digest'),str) or not DIGEST.fullmatch(row['digest']):raise ValueError('SHA256 descriptor required')
    if type(row.get('size')) is not int or not 0<row['size']<=128*1024**3:raise ValueError('bounded descriptor size required')
    return {k:row[k] for k in ('mediaType','digest','size') if k in row}


def identity(raw,expected=None):
    observed='sha256:'+sha256(raw).hexdigest()
    if expected is not None and observed!=expected:raise ValueError('registry metadata digest mismatch')
    obj=json.loads(raw)
    if not isinstance(obj,dict):raise ValueError('registry JSON object required')
    return obj,observed


def layer_artifacts(lock,index,destination):
    """Acquire one bounded layer and extract only explicit llama ELF artifacts.

    This is not an OCI rootfs assembler: it never interprets symlinks, whiteouts,
    entrypoints or package scripts. The exact selected layer is retained outside
    source for reproducible inspection and licensing review.
    """
    from rocm.lab import ensure_outside_repo,hash_file
    if type(index) is not int or index<0 or index>=len(lock['layers']):raise ValueError('selected layer index required')
    repository=lock['repository'].removeprefix('docker.io/')
    if not re.fullmatch(r'[a-z0-9]+(?:[._-][a-z0-9]+)*/[a-z0-9]+(?:[._-][a-z0-9]+)*',repository):raise ValueError('public repository required')
    layer=descriptor(lock['layers'][index])
    if layer['size']>256*1024**2:raise ValueError('selective layer exceeds256MiB admission limit; do not pull full image')
    dest=Path(destination).absolute()
    if any(p.is_symlink() for p in (dest,*dest.parents)):raise ValueError('no output symlinks')
    dest=ensure_outside_repo(dest)
    if dest.exists() or shutil.disk_usage(dest.parent).free<layer['size']+2*1024**3:raise ValueError('new output and twoGiB extraction reserve required')
    token=json.loads(request('https://auth.docker.io/token?'+urlencode({'service':'registry.docker.io','scope':f'repository:{repository}:pull'}))[0])['token']
    url='https://registry-1.docker.io/v2/'+repository+'/blobs/'+layer['digest']
    with tempfile.TemporaryDirectory(dir=dest.parent) as temp:
        temp=Path(temp);blob=temp/'layer.tar.gz';count=0
        req=Request(url,headers={'Authorization':'Bearer '+token,'User-Agent':'VegaRevive-OCI-audit/0.11'})
        with build_opener(SecureRedirect()).open(req,timeout=45) as reply,blob.open('xb') as output:
            while block:=reply.read(1024**2):
                count+=len(block)
                if count>layer['size']:raise ValueError('layer exceeds declared size')
                if shutil.disk_usage(temp).free<len(block)+RESERVE:raise ValueError('layer acquisition reached required disk reserve')
                output.write(block)
        if count!=layer['size'] or 'sha256:'+hash_file(blob)!=layer['digest']:raise ValueError('layer digest/size mismatch')
        selected=extract_artifacts(blob,temp/'artifacts')
        report={'schema':1,'status':'PASS','scope':'SELECTED_IMMUTABLE_OCI_LAYER_ARTIFACTS','image':lock['immutable_image'],
            'layer_index':index,'layer':layer,'files':selected,'full_image_materialized':False,'gpu_execution':'NOT_RUN',
            'code_execution':'NOT_RUN','limitation':'Selected layers alone do not establish usable runtime, source correspondence or complete image contents.'}
        (temp/'ARTIFACTS.json').write_text(json.dumps(report,indent=2)+'\n')
        os.rename(temp,dest)
        return report


def extract_artifacts(blob,destination):
    from inference.hip_package import NAMES
    from rocm.lab import hash_file,ensure_outside_repo
    destination=Path(destination).absolute()
    if any(p.is_symlink() for p in (destination,*destination.parents)):raise ValueError('no artifact output symlinks')
    destination=ensure_outside_repo(destination);destination.mkdir(mode=0o700)
    with safe_members(blob) as members:
        return _extract_members(members,destination)


def _extract_members(members,destination):
    from inference.hip_package import NAMES
    from rocm.lab import hash_file
    selected=[]
    for archive,item in members:
            name=item.name
            if name.startswith('./'):name=name[2:]
            path=PurePosixPath(name)
            # Explicit artifact names only. Nonselected OCI links are never used.
            versioned=re.fullmatch(r'lib(?:ggml(?:-(?:hip|base|cpu(?:-[a-z0-9]+)?))?|llama(?:-common)?|mtmd)\.so(?:\.[0-9]+){0,4}',path.name)
            if path.parent.as_posix() not in ('usr/local/bin','usr/local/lib') or (path.name not in NAMES and not versioned):continue
            if item.issym() or item.islnk():continue  # ELF payload follows a separately bounded regular name.
            if not item.isfile() or item.size>512*1024**2:raise ValueError('bounded regular artifact required')
            target=destination/path.name
            if target.exists():raise ValueError('artifact basename collision')
            stream=archive.extractfile(item)
            if stream is None:raise ValueError('artifact missing')
            if shutil.disk_usage(destination).free<item.size+RESERVE:raise ValueError('artifact extraction would consume required disk reserve')
            with stream,target.open('xb') as output:
                while block:=stream.read(1024**2):
                    if shutil.disk_usage(destination).free<len(block)+RESERVE:raise ValueError('artifact extraction reached required disk reserve')
                    output.write(block)
            with target.open('rb') as header:magic=header.read(4)
            if target.stat().st_size!=item.size or magic!=b'\x7fELF':raise ValueError('artifact is not exact ELF payload')
            target.chmod(0o600) # Analysis-only input, not an executable installation.
            selected.append({'path':path.name,'source_member':name,'bytes':item.size,'sha256':hash_file(target)})
    return selected


def inspect(repository,reference):
    if not re.fullmatch(r'[a-z0-9]+(?:[._-][a-z0-9]+)*/[a-z0-9]+(?:[._-][a-z0-9]+)*',repository):raise ValueError('one public Docker Hub owner/repository required')
    if not DIGEST.fullmatch(reference) and not re.fullmatch(r'[A-Za-z0-9_][A-Za-z0-9_.-]{0,127}',reference):raise ValueError('exact tag or SHA256 reference required')
    auth='https://auth.docker.io/token?'+urlencode({'service':'registry.docker.io','scope':f'repository:{repository}:pull'})
    token=json.loads(request(auth)[0])['token']
    headers={'Authorization':'Bearer '+token,'Accept':ACCEPT}
    prefix='https://registry-1.docker.io/v2/'+repository
    raw,response=request(prefix+'/manifests/'+reference,headers)
    document,index_digest=identity(raw,reference if DIGEST.fullmatch(reference) else None)
    claimed=next((v for k,v in response.items() if k.lower()=='docker-content-digest'),None)
    if claimed is not None and claimed!=index_digest:raise ValueError('registry claimed digest differs from bytes')
    manifest_digest=index_digest
    if 'manifests' in document:
        selected=[x for x in document['manifests'] if x.get('platform',{}).get('os')=='linux' and x.get('platform',{}).get('architecture')=='amd64' and x.get('platform',{}).get('variant') in (None,'')]
        if len(selected)!=1:raise ValueError('unique Linux amd64 image required')
        selected=descriptor(selected[0]);raw,_=request(prefix+'/manifests/'+selected['digest'],headers)
        if len(raw)!=selected['size']:raise ValueError('selected manifest size differs')
        document,manifest_digest=identity(raw,selected['digest'])
    if document.get('schemaVersion')!=2 or not isinstance(document.get('layers'),list) or len(document['layers'])>1024:raise ValueError('supported bounded OCI/schema2 manifest required')
    config=descriptor(document['config']);layers=[descriptor(x) for x in document['layers']]
    raw,_=request(prefix+'/blobs/'+config['digest'],headers)
    if len(raw)!=config['size']:raise ValueError('image configuration size differs')
    config_doc,_=identity(raw,config['digest'])
    if config_doc.get('os')!='linux' or config_doc.get('architecture')!='amd64':raise ValueError('image config platform mismatch')
    settings=config_doc.get('config') or {}
    return {'schema':1,'status':'PASS','scope':'REMOTE_OCI_METADATA_ONLY','repository':'docker.io/'+repository,
        'requested_reference':reference,'index_digest':index_digest,'manifest_digest':manifest_digest,
        'immutable_image':'docker.io/'+repository+'@'+manifest_digest,'config':config,'layers':layers,
        'compressed_layer_bytes':sum(x['size'] for x in layers),'layer_count':len(layers),
        'image_configuration':{'os':config_doc['os'],'architecture':config_doc['architecture'],
            'user':settings.get('User'),'working_directory':settings.get('WorkingDir'),
            'entrypoint':settings.get('Entrypoint'),'cmd':settings.get('Cmd'),
            'environment_keys':sorted({x.split('=',1)[0] for x in settings.get('Env',[])}),
            'exposed_ports':sorted((settings.get('ExposedPorts') or {}).keys()),
            'label_keys':sorted((settings.get('Labels') or {}).keys())},
        'layers_downloaded':False,'image_code_executed':False,'native_architecture_verified':False,
        'hardware_execution':'NOT_RUN','limitation':'Manifest/config integrity establishes image identity, not layer contents, source correspondence, licenses or usable gfx900 kernels.'}


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('repository',nargs='?');p.add_argument('reference',nargs='?')
    p.add_argument('--artifacts-from',type=Path);p.add_argument('--layer',type=int);p.add_argument('--destination',type=Path);a=p.parse_args()
    try:
        if a.artifacts_from:
            if a.repository or a.reference or a.layer is None or a.destination is None:raise ValueError('choose one explicit image metadata/layer/destination')
            if a.artifacts_from.is_symlink() or a.artifacts_from.stat().st_size>MAX_METADATA:raise ValueError('bounded regular metadata lock required')
            result=layer_artifacts(json.loads(a.artifacts_from.read_text()),a.layer,a.destination)
        else:
            if not a.repository or not a.reference or a.layer is not None or a.destination:raise ValueError('repository and reference required')
            result=inspect(a.repository,a.reference)
        print(json.dumps(result,indent=2,allow_nan=False))
    except (OSError,ValueError,KeyError,TypeError) as error:p.exit(2,f'OCI metadata: {error}\n')


if __name__=='__main__':main()
