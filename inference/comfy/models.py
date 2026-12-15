"""Explicit, byte-budgeted model acquisition with pinned SHA-256 and resumable files."""
from hashlib import file_digest
import os
from pathlib import Path,PurePosixPath
import shutil
from urllib.parse import urlsplit
from urllib.request import Request,urlopen
from .planner import lock


def acquire(directory,names,*,download_models=False,license_reviewed=False,budget_bytes=0):
    if download_models is not True or license_reviewed is not True:raise ValueError('explicit model-download opt-in and independent license review required')
    return acquire_pinned(lock()["model"],directory,names,budget_bytes,license_reviewed=license_reviewed,download_models=download_models)


def acquire_pinned(source,directory,names,budget_bytes,*,license_reviewed,download_models):
    if license_reviewed is not True or download_models is not True:raise ValueError("explicit approval required")
    records={r['path']:r for r in source['files']}
    if not isinstance(names,list) or not names or len(set(names))!=len(names) or set(names)-records.keys():raise ValueError('unique pinned model filenames required')
    total=sum(records[n]['bytes'] for n in names)
    if type(budget_bytes) is not int or budget_bytes<total:raise ValueError('explicit byte budget is below the requested checkpoint total')
    directory=Path(directory).absolute()
    if any(p.is_symlink() for p in (directory,*directory.parents)):raise ValueError('model cache must not traverse symlinks')
    directory.mkdir(parents=True,mode=0o700,exist_ok=True)
    remaining_bytes=sum(max(0,records[n]['bytes']-max(
        (p.stat().st_size for p in (directory/n,directory/(n+'.partial')) if p.is_file()),default=0)) for n in names)
    if remaining_bytes and shutil.disk_usage(directory).free<remaining_bytes+1024**3:raise ValueError('insufficient disk reserve; no model download started')
    completed=[]
    for name in names:
        row=records[name];path=directory/name
        if not PurePosixPath(name).parts or any(s in PurePosixPath(name).parts for s in ('..','.')) or PurePosixPath(name).is_absolute():raise ValueError('invalid model path')
        if any(p.is_symlink() for p in path.parents):raise ValueError('model subdirectory traverses a symbolic link')
        path.parent.mkdir(parents=True,exist_ok=True)
        if path.is_symlink():raise ValueError('model destination cannot be a symlink')
        pending=path.with_suffix(path.suffix+'.partial')
        if pending.is_symlink() or (pending.exists() and (not pending.is_file() or pending.stat().st_nlink!=1)):raise ValueError('invalid partial-download path')
        candidate=path if path.exists() else pending
        if not path.exists():
            offset=pending.stat().st_size if pending.exists() else 0
            if not 0<=offset<=row['bytes']:raise ValueError('partial file exceeds pinned model size')
            if offset<row['bytes']:
                url=f'https://huggingface.co/{source["repository"]}/resolve/{source["commit"]}/{name}'
                headers={'Range':f'bytes={offset}-'} if offset else {}
                with urlopen(Request(url,headers=headers),timeout=30) as response:
                    if urlsplit(response.geturl()).scheme!='https' or (offset and (response.status!=206 or not response.headers.get('Content-Range','').startswith(f'bytes {offset}-'))):
                        raise ValueError('server did not admit an exact HTTPS resume offset')
                    with pending.open('ab' if pending.exists() else 'xb') as output:
                        remaining=row['bytes']-offset
                        while remaining:
                            block=response.read(min(1024**2,remaining))
                            if not block:raise ValueError('interrupted model download retained for resume')
                            output.write(block);remaining-=len(block)
                        if response.read(1):raise ValueError('model response exceeds pinned size')
                        output.flush();os.fsync(output.fileno())
        with candidate.open('rb') as handle:actual=file_digest(handle,'sha256').hexdigest()
        if candidate.stat().st_size!=row['bytes'] or actual!=row['sha256']:raise ValueError('model digest differs; file retained for investigation')
        if candidate==pending:os.link(pending,path);pending.unlink()
        completed.append({'path':str(path),'sha256':actual,'bytes':row['bytes']})
    return {'status':'VERIFIED','scope':'download integrity only','files':completed,'model_execution':'NOT_RUN','license_eligibility':'operator-attested; not independently certified'}
