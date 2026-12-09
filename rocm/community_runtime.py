"""Acquire immutable ROCm image layers and inspect selected runtime libraries.

No image entrypoint, package hook, GPU command or global installation is run.
This produces an explicit partial image, not a container or production runtime.
"""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path,PurePosixPath
import posixpath
import re
import shutil
import tempfile
import time
from urllib.parse import urlencode
from urllib.request import Request,build_opener
from .community import record,external,GIB,RESERVE
from .oci import request,SecureRedirect,descriptor,safe_members
from .lab import LabError,hash_file


def cache_layer(profile,index,cache):
    image=record(profile);layers=image['layers']
    if type(index) is not int or not 0<=index<len(layers):raise LabError('explicit valid layer index required')
    row=descriptor(layers[index]);cache=external(cache);cache.mkdir(mode=0o700,parents=True,exist_ok=True)
    output=cache/(row['digest'].split(':')[1]+'.tar.gz')
    if output.is_symlink():raise LabError('cached layer identity changed')
    if output.exists():
        if output.is_symlink() or not output.is_file() or output.stat().st_size!=row['size'] or 'sha256:'+hash_file(output)!=row['digest']:
            raise LabError('cached layer identity changed')
        return {'status':'PASS','cache_hit':True,'path':str(output),'layer':row}
    if shutil.disk_usage(cache).free<row['size']+RESERVE:raise LabError('insufficient space for locked compressed layer and reserve')
    repo=image['repository'].removeprefix('docker.io/')
    token=json.loads(request('https://auth.docker.io/token?'+urlencode({'service':'registry.docker.io','scope':f'repository:{repo}:pull'}))[0])['token']
    req=Request('https://registry-1.docker.io/v2/'+repo+'/blobs/'+row['digest'],headers={'Authorization':'Bearer '+token,'User-Agent':'VegaRevive-runtime-audit/0.11'})
    with tempfile.TemporaryDirectory(dir=cache) as temp:
        partial=Path(temp)/'layer';count=0;digest=sha256();start=time.monotonic();reported=0
        with build_opener(SecureRedirect()).open(req,timeout=60) as response,partial.open('xb') as stream:
            while block:=response.read(1024**2):
                count+=len(block)
                if count>row['size'] or time.monotonic()-start>3600:raise LabError('layer acquisition exceeded byte/time bound')
                if shutil.disk_usage(cache).free<len(block)+RESERVE:raise LabError('layer acquisition reached disk reserve')
                stream.write(block);digest.update(block)
                if count-reported>=512*1024**2:
                    print(f'Cached {count}/{row["size"]} bytes',file=__import__('sys').stderr,flush=True);reported=count
        if count!=row['size'] or 'sha256:'+digest.hexdigest()!=row['digest']:raise LabError('acquired layer digest/size differs')
        partial.chmod(0o400)
        os.link(partial,output)
    return {'status':'PASS','cache_hit':False,'path':str(output),'layer':row,'elapsed_s':time.monotonic()-start}


def selected(name):
    path=PurePosixPath(name.removeprefix('./'));parts=path.parts
    if path.parent.as_posix()=='usr/local/lib' and re.fullmatch(r'librccl\.so(?:\.[0-9.]+)?',path.name):return True
    if len(parts)<3 or parts[0]!='opt' or not re.fullmatch(r'rocm(?:-[0-9.]+)?',parts[1]):return False
    # Preserve shared runtime libraries, native rocBLAS kernels and their index.
    return bool(re.search(r'\.so(?:\.[A-Za-z0-9_.-]+)?$',path.name) or
                ('rocblas' in parts and 'library' in parts and path.suffix in ('.dat','.co','.hsaco','.yaml')))


def included(name,selection):
    if not selected(name):return False
    if selection=='all':return True
    if selection == 'compute':
        path = PurePosixPath(name)
        # The locked images replace the /opt RCCL package with gfx900 RCCL
        # under /usr/local/lib. Skip the base payload that the overlay removes.
        if re.fullmatch(r'librccl\.so(?:\.[0-9.]+)?', path.name):
            return path.parent.as_posix() == 'usr/local/lib'
        return included(name, 'llama') or bool(re.fullmatch(r'librocm_smi64\.so(?:\.[0-9.]+)?', path.name))
    if selection!='llama':raise LabError('unknown runtime selection policy')
    path=PurePosixPath(name)
    # Derived from the actual published ggml HIP/BLAS DT_NEEDED closure.
    provider=re.fullmatch(r'lib(?:amdhip64|hsa-runtime64|amd_comgr|hipblas(?:lt)?|rocblas|rocsolver|rocroller|rocprofiler-register|hiprtc(?:-builtins)?|roctx64|LLVM(?:-[0-9.]+)?)\.so(?:\.[A-Za-z0-9_.-]+)?',path.name)
    if provider:return True
    if 'rocblas' in path.parts and 'library' in path.parts:
        architectures=re.findall(r'gfx[0-9a-f]+',name)
        return not architectures or all(x=='gfx900' for x in architectures)
    return False


def kernel_inventory(runtime):
    """Decode every selected rocBLAS kernel carrier, including bounded CCOB."""
    from .lab import gfx900_elf
    from .inventory import paired_code_objects
    runtime=external(runtime);manifest=runtime/'RUNTIME.json'
    if manifest.is_symlink() or not manifest.is_file() or manifest.stat().st_size>16*1024**2:raise LabError('bounded regular runtime receipt required')
    source=json.loads(manifest.read_text());objects=[];failed=[];formats={}
    for row in source['regular_files']:
        if Path(row['path']).suffix not in ('.co','.hsaco'):continue
        path=runtime/row['path']
        if path.is_symlink() or not path.resolve().is_relative_to(runtime) or not path.is_file() or hash_file(path)!=row['sha256']:
            raise LabError('kernel carrier path/content differs from runtime receipt')
        try:
            with path.open('rb') as stream:magic=stream.read(4)
            if magic==b'CCOB':
                if path.stat().st_size>32*1024**2:raise LabError('compressed kernel carrier exceeds budget')
                entries=paired_code_objects(path.read_bytes())
                if any(not x['native_gfx900_hsa'] for x in entries):raise LabError('non-gfx900 image in carrier')
                objects.extend({'path':row['path'],'source_sha256':row['sha256'],'format':'CCOB_V3_ZSTD','elf':x} for x in entries)
                kind='CCOB_V3_ZSTD'
            else:
                objects.append({'path':row['path'],'source_sha256':row['sha256'],'format':'ELF','elf':gfx900_elf(path)})
                kind='ELF'
            formats[kind]=formats.get(kind,0)+1
        except (LabError,ValueError,OSError) as error:failed.append({'path':row['path'],'error':str(error)})
    return {'schema':1,'status':'PASS' if objects and not failed else 'FAIL','scope':'EVERY_SELECTED_ROCBLAS_KERNEL_FILE_WITH_CCOB_DECOMPRESSION',
        'objects':objects,'failed':failed,'input_formats':formats,'selected_kernel_files_examined':sum(formats.values())+len(failed),
        'runtime_manifest_sha256':hash_file(manifest),'gpu_execution':'NOT_RUN','runtime_initialization':'NOT_RUN'}


def image_link_target(name,target):
    if not isinstance(target,str) or not target or '\\' in target or '\x00' in target:raise LabError('invalid runtime link')
    parts=[] if target.startswith('/') else list(PurePosixPath(name).parent.parts)
    for part in target.split('/'):
        if part in ('','.'):continue
        if part=='..':
            if not parts:raise LabError('runtime link escapes image root')
            parts.pop()
        else:parts.append(part)
    return '/'.join(parts)


def link_target(name,target):
    result=image_link_target(name,target)
    if not selected(result):raise LabError('runtime hardlink escapes selected library domain')
    return result


def runtime_subtree(name):
    """Whether replacing this path could remove any selected runtime member."""
    parts=PurePosixPath(name).parts
    return (not parts or parts in (('usr',),('usr','local'),('usr','local','lib')) or
            PurePosixPath(name).parent.as_posix()=='usr/local/lib' and bool(re.fullmatch(r'librccl\.so(?:\.[0-9.]+)?',PurePosixPath(name).name)) or parts==('opt',) or
            len(parts)>=2 and parts[0]=='opt' and bool(re.fullmatch(r'rocm(?:-[0-9.]+)?',parts[1])))


def stage(profile,cache,destination,budget,selection='all'):
    image=record(profile);cache=external(cache);destination=external(destination)
    if type(budget) is not int or not 0<budget<=12*GIB:raise LabError('explicit positive runtime budget up to12GiB required')
    if selection not in ('all','llama','compute'):raise LabError('unknown runtime selection policy')
    if destination.exists():raise LabError('new private runtime output required')
    if shutil.disk_usage(destination.parent).free<budget+RESERVE:raise LabError('runtime budget plus reserve unavailable')
    blobs=[]
    layers=[descriptor(row) for row in image['layers']]
    for row in layers:
        blob=cache/(row['digest'].split(':')[1]+'.tar.gz')
        if blob.is_symlink() or not blob.is_file() or blob.stat().st_size!=row['size'] or 'sha256:'+hash_file(blob)!=row['digest']:
            raise LabError('all locked image layers must be acquired and verified before partial runtime staging')
        blobs.append(blob)
    destination.mkdir(mode=0o700);files={};links={};link_layers={};external_links={};history=[];used=0;directory_links={};ignored_links=[];noop_whiteouts=[];whiteout_history=[];context={}
    try:
        for layer_index,blob in enumerate(blobs):
            context={'phase':'READING_LAYER','layer_index':layer_index,'layer_digest':layers[layer_index]['digest']}
            with safe_members(blob,max_expanded=64*GIB,max_member=16*GIB) as members:
                for archive,item in members:
                    name=PurePosixPath(item.name.removeprefix('./')).as_posix()
                    context={'phase':'READING_MEMBER','layer_index':layer_index,'layer_digest':layers[layer_index]['digest'],
                        'member':name,'member_type':item.type.decode(errors='replace'),'member_bytes':item.size,
                        'link_target':item.linkname if item.issym() or item.islnk() else None}
                    if PurePosixPath(name).name.startswith('.wh.'):
                        marker=PurePosixPath(name).name;removed=marker.removeprefix('.wh.')
                        if not item.isfile() or item.size!=0 or removed in ('','.','..'):
                            raise LabError('bounded empty regular OCI whiteout marker required')
                        opaque=marker=='.wh..wh..opq'
                        original=posixpath.join(posixpath.dirname(name),removed)
                        affected=posixpath.dirname(name) if opaque else original
                        if runtime_subtree(affected):
                            matches=lambda path:not affected or path==affected or path.startswith(affected+'/')
                            event={'path':name,'affected_path':affected,'layer_index':layer_index,'opaque':opaque,
                                'deleted_files':[],'deleted_links':[],'deleted_directory_links':[],
                                'current_layer_preserved':[]}
                            for path,row in list(files.items()):
                                if not matches(path):continue
                                if row['layer_index']==layer_index:event['current_layer_preserved'].append(path);continue
                                output=destination/path
                                if output.is_symlink() or not output.is_file():raise LabError('generated runtime file changed before whiteout')
                                output.unlink();used-=row['bytes'];event['deleted_files'].append(row);files.pop(path)
                            for path,target in list(links.items()):
                                if not matches(path):continue
                                if link_layers[path]==layer_index:event['current_layer_preserved'].append(path);continue
                                event['deleted_links'].append({'path':path,'target':target,'layer_index':link_layers.pop(path)});links.pop(path)
                            for path,row in list(external_links.items()):
                                if not matches(path):continue
                                if row['layer_index']==layer_index:event['current_layer_preserved'].append(path);continue
                                event['deleted_links'].append(row);external_links.pop(path)
                            for path,source_layer in list(directory_links.items()):
                                if not matches(path):continue
                                if source_layer==layer_index:event['current_layer_preserved'].append(path);continue
                                event['deleted_directory_links'].append({'path':path,'layer_index':source_layer});directory_links.pop(path)
                            whiteout_history.append(event)
                            if not any(event[key] for key in ('deleted_files','deleted_links','deleted_directory_links')):
                                noop_whiteouts.append({'path':name,'affected_path':affected,'layer_index':layer_index,
                                    'disposition':'NO_RELEVANT_LOWER_OBJECTS','selected_state_changed':False})
                        continue
                    if item.isdir():directory_links.pop(name,None)
                    elif not selected(name) and runtime_subtree(name) and (item.issym() or item.islnk() or item.isfile()):
                        if any(path.startswith(name+'/') for path in (*files,*links,*external_links)):
                            raise LabError('runtime directory replacement would invalidate selected descendants')
                        directory_links[name]=layer_index
                        if item.issym() or item.islnk():ignored_links.append({'path':name,'target':item.linkname,'layer_index':layer_index,'followed':False})
                    if not included(name,selection):continue
                    if any(parent.as_posix() in directory_links or parent.as_posix() in files or parent.as_posix() in links or parent.as_posix() in external_links
                           for parent in PurePosixPath(name).parents):
                        raise LabError('selected runtime path traverses a source link or regular-file parent')
                    if any(path.startswith(name+'/') for path in (*files,*links,*external_links)):
                        raise LabError('selected runtime replacement would invalidate descendants')
                    if item.issym():
                        target=image_link_target(name,item.linkname)
                        if selected(target):
                            links[name]=target;link_layers[name]=layer_index;external_links.pop(name,None)
                        else:
                            external_links[name]={'path':name,'target':target,'source_target':item.linkname,'layer_index':layer_index,
                                'reason':'EXTERNAL_IMAGE_DEPENDENCY_NOT_MATERIALIZED'}
                            links.pop(name,None);link_layers.pop(name,None)
                        if name in files:
                            used-=files[name]['bytes'];(destination/name).unlink();files.pop(name)
                        continue
                    if item.islnk():
                        source_name=link_target(name,'/'+item.linkname.removeprefix('./').lstrip('/'))
                        if source_name not in files:raise LabError('runtime hardlink requires an already selected regular source')
                        source_row=files[source_name];old=files.get(name)
                        next_used=used+source_row['bytes']-(old['bytes'] if old else 0)
                        if next_used>budget:raise LabError('selected runtime exceeds declared extraction budget')
                        target=destination/name;target.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
                        fd,tmpname=tempfile.mkstemp(dir=target.parent);os.close(fd);tmp=Path(tmpname);tmp.unlink()
                        try:os.link(destination/source_name,tmp);tmp.replace(target)
                        finally:tmp.unlink(missing_ok=True)
                        files[name]={'path':name,'bytes':source_row['bytes'],'sha256':source_row['sha256'],'layer_index':layer_index,'hardlink_source':source_name}
                        if old:history.append({'path':name,'previous_sha256':old['sha256'],'replacement_sha256':source_row['sha256'],'layer_index':layer_index})
                        links.pop(name,None);link_layers.pop(name,None);external_links.pop(name,None);used=next_used
                        continue
                    if not item.isfile() or item.size>4*GIB:raise LabError('bounded regular selected runtime payload required')
                    old=files.get(name);next_used=used+item.size-(old['bytes'] if old else 0)
                    if next_used>budget:raise LabError('selected runtime exceeds declared extraction budget')
                    target=destination/name;target.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
                    with archive.extractfile(item) as source,tempfile.NamedTemporaryFile(dir=target.parent,delete=False) as out:
                        tmp=Path(out.name);actual=0;digest=sha256()
                        try:
                            while block:=source.read(1024**2):
                                actual+=len(block)
                                if actual>item.size or shutil.disk_usage(destination).free<len(block)+RESERVE:raise LabError('runtime extraction byte/reserve bound')
                                digest.update(block);out.write(block)
                            if actual!=item.size:raise LabError('runtime payload truncated')
                        except BaseException:
                            tmp.unlink(missing_ok=True);raise
                    tmp.chmod(0o400);tmp.replace(target)
                    if old:history.append({'path':name,'previous_sha256':old['sha256'],'replacement_sha256':digest.hexdigest(),'layer_index':layer_index})
                    files[name]={'path':name,'bytes':actual,'sha256':digest.hexdigest(),'layer_index':layer_index};links.pop(name,None);link_layers.pop(name,None);external_links.pop(name,None);used=next_used
            if 'sha256:'+hash_file(blob)!=layers[layer_index]['digest']:raise LabError('cached layer changed during staging')
        resolved=[];unresolved=list(external_links.values())
        for name,target in links.items():
            context={'phase':'RESOLVING_LINK','member':name,'link_target':target,'layer_index':link_layers[name]}
            seen={name};final=target
            while final in links:
                if final in seen:raise LabError('cyclic runtime symlink')
                seen.add(final);final=links[final]
            if final not in files:
                unresolved.append({'path':name,'target':target,'layer_index':link_layers[name]});continue
            output=destination/name;output.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
            output.symlink_to(os.path.relpath(destination/final,output.parent));resolved.append({'path':name,'target':final,
                'source_target':target,'layer_index':link_layers[name]})
        result={'schema':1,'status':'PARTIAL' if unresolved or not files else 'PASS','scope':'SELECTED_IMMUTABLE_IMAGE_RUNTIME_LIBRARIES','profile':profile,
            'image':image['immutable_image'],'selection_policy':selection,'regular_files':list(files.values()),'links':resolved,'unresolved_links':unresolved,
            'ordered_layers':layers,'ignored_directory_links':ignored_links,'image_completeness':'PARTIAL_IMAGE',
            'noop_whiteouts':noop_whiteouts,'whiteout_history':whiteout_history,
            'overlay_history':history,'selected_bytes':used,'budget_bytes':budget,'full_image_materialized':False,
            'runtime_initialization':'NOT_RUN','gpu_execution':'NOT_RUN','production_qualified':False,
            'limitations':['Only shared libraries/rocBLAS kernel data selected; no scripts, headers, static archives or package hooks installed.',
                'Host system ABI still required; selection does not certify complete runtime closure or correct GPU dispatch.']}
        receipt=destination/'RUNTIME.json';receipt.write_text(json.dumps(result,indent=2)+'\n');receipt.chmod(0o400)
        return result
    except BaseException as error:
        receipt=destination/'FAILED.json';receipt.write_text(json.dumps({'status':'FAIL','reason':str(error),'profile':profile,
            'image':image['immutable_image'],'ordered_layers':layers,'selected_bytes':used,'partial_output':True,
            'noop_whiteouts':noop_whiteouts,'whiteout_history':whiteout_history,'ignored_directory_links':ignored_links,
            'failure_context':context,'error_type':type(error).__name__,
            'full_image_materialized':False,'hardware_execution':'NOT_RUN'})+'\n');receipt.chmod(0o400)
        raise


def main():
    p=argparse.ArgumentParser(description=__doc__);s=p.add_subparsers(dest='action',required=True)
    a=s.add_parser('fetch');a.add_argument('profile');a.add_argument('--layer',required=True,type=int);a.add_argument('--cache',required=True,type=Path)
    a=s.add_parser('stage');a.add_argument('profile');a.add_argument('--cache',required=True,type=Path);a.add_argument('--destination',required=True,type=Path);a.add_argument('--budget-bytes',required=True,type=int);a.add_argument('--selection',choices=['all','llama','compute'],default='all')
    a=s.add_parser('audit-kernels');a.add_argument('runtime',type=Path)
    a=p.parse_args()
    try:
        if a.action=='fetch':result=cache_layer(a.profile,a.layer,a.cache)
        elif a.action=='audit-kernels':result=kernel_inventory(a.runtime)
        else:result=stage(a.profile,a.cache,a.destination,a.budget_bytes,a.selection)
        print(json.dumps(result,indent=2))
    except (OSError,ValueError,KeyError,TypeError,LabError) as error:p.exit(2,f'Community runtime layers: {error}\n')


if __name__=='__main__':main()
