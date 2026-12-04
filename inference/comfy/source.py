"""Stage pinned upstream source without installing dependencies or running its code."""
from hashlib import file_digest
import json
from pathlib import Path,PurePosixPath
import shutil
import tarfile
import tempfile
from .planner import lock,HERE


def stage(archive,destination):
    spec=lock()['comfy_source_archive'];archive=Path(archive);destination=Path(destination).absolute()
    if archive.is_symlink() or not archive.is_file() or archive.stat().st_size!=spec['bytes']:raise ValueError('regular pinned ComfyUI source archive required')
    with archive.open('rb') as handle:
        if file_digest(handle,'sha256').hexdigest()!=spec['sha256']:raise ValueError('source archive SHA-256 differs')
    if destination.exists() or any(p.is_symlink() for p in (destination,*destination.parents)):raise ValueError('new source directory without symlink traversal required')
    if shutil.disk_usage(destination.parent).free<512*1024**2:raise ValueError('source extraction disk reserve required')
    commit=next(r['commit'] for r in lock()['repositories'] if r['repository']=='Comfy-Org/ComfyUI')
    prefix='ComfyUI-'+commit;seen=set();total=0;files={}
    with tempfile.TemporaryDirectory(dir=destination.parent) as temporary:
        output=Path(temporary)/'source';output.mkdir()
        with tarfile.open(archive,'r:gz') as source:
            for item in source:
                path=PurePosixPath(item.name)
                if not path.parts or path.parts[0]!=prefix or path.is_absolute() or '..' in path.parts or '\\' in item.name or ':' in item.name:
                    raise ValueError('source archive escaped its pinned root')
                if len(path.parts)==1:
                    if not item.isdir():raise ValueError('invalid source root')
                    continue
                name=PurePosixPath(*path.parts[1:]).as_posix()
                if name in seen or not (item.isfile() or item.isdir()) or not 0<=item.size<=16*1024**2:raise ValueError('duplicate, linked or oversized source member')
                seen.add(name);total+=item.size
                if total>128*1024**2 or len(seen)>10000:raise ValueError('source archive exceeds extraction bounds')
                target=output/name
                if item.isdir():target.mkdir(parents=True,exist_ok=True);continue
                target.parent.mkdir(parents=True,exist_ok=True)
                with source.extractfile(item) as src,target.open('xb') as dst:shutil.copyfileobj(src,dst)
                with target.open('rb') as handle:files[name]=file_digest(handle,'sha256').hexdigest()
        for required in ('main.py','requirements.txt','LICENSE','comfy/ldm/minimax/model.py'):
            if required not in files:raise ValueError('incomplete pinned ComfyUI source tree')
        with archive.open('rb') as handle:
            if file_digest(handle,'sha256').hexdigest()!=spec['sha256']:raise ValueError('source archive changed during extraction')
        manifest={'schema':1,'commit':commit,'archive_sha256':spec['sha256'],'files':files,'dependencies_installed':False,'execution':'NOT_RUN'}
        (output/'VEGAREVIVE-SOURCE.json').write_text(json.dumps(manifest,indent=2)+'\n')
        output.rename(destination)
    return {'status':'VERIFIED','scope':'source archive and extraction only','commit':commit,'files':len(files),
            'directory':str(destination),'application_startup':'NOT_RUN','hardware_execution':'NOT_RUN'}


def install_node(source):
    source=Path(source)
    if source.is_symlink() or not (source/'VEGAREVIVE-SOURCE.json').is_file():raise ValueError('verified staged ComfyUI source required')
    target=source/'custom_nodes/VegaRevive'
    if target.exists() or target.is_symlink():raise ValueError('custom node destination exists; refusing replacement')
    target.mkdir()
    shutil.copyfile(HERE/'node.py',target/'__init__.py')
    return {'status':'IMPLEMENTED_UNVERIFIED','directory':str(target),'upstream_core_modified':False,
            'launch_requirement':'VegaRevive source or SDK must be on PYTHONPATH','controls':'read-only diagnostics'}
