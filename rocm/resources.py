"""Read-only build resource admission and configurable external storage roles.

This supplements the existing isolated lab; it never creates, cleans or mounts
storage and never reserves resources for another process.
"""
import argparse
import json
import os
from pathlib import Path
import shutil
from .lab import REPO, LabError

ROLES=('build','cache','artifact','tmp')
GIB=1024**3


def storage_path(value):
    if not isinstance(value,(str,os.PathLike)) or not str(value) or not Path(value).is_absolute():
        raise LabError('storage roles require nonempty absolute paths')
    path=Path(value)
    if any(p.is_symlink() for p in (path,*path.parents)):raise LabError('storage role traverses a symlink')
    resolved=path.resolve()
    if resolved in REPO.parents or resolved.is_relative_to(REPO):raise LabError('use external non-root storage roles')
    return str(resolved)


def locations(environ=None):
    env=os.environ if environ is None else environ
    base=Path(env.get('VEGAREVIVE_WORK_ROOT',str(REPO.parent/'vegarevive-work'))).absolute()
    result={}
    for role in ROLES:
        value=env.get('VEGAREVIVE_'+role.upper()+'_DIR',str(base/role))
        result[role]=storage_path(value)
    return result


def compiler_tmp_path(build,environ=None):
    """Compiler scratch defaults to the admitted build, with an explicit override."""
    env=os.environ if environ is None else environ
    return storage_path(env.get('VEGAREVIVE_TMP_DIR',str(Path(build)/'tmp')))


def existing_parent(path):
    p=Path(path)
    while not p.exists():p=p.parent
    if not p.is_dir():raise LabError('storage ancestor is not a directory')
    return p


def memory_available():
    try:
        rows=Path('/proc/meminfo').read_text().splitlines()
        return int(next(row.split()[1] for row in rows if row.startswith('MemAvailable:')))*1024
    except (OSError,ValueError,StopIteration):return None


def plan(paths,requirements=None,*,available_memory=None,memory_bytes=0,reserve_bytes=GIB,jobs=1):
    if not isinstance(paths,dict) or set(paths)!=set(ROLES):raise LabError('all four storage roles required')
    paths={role:storage_path(paths[role]) for role in ROLES}
    needs={role:0 for role in ROLES} if requirements is None else requirements
    if not isinstance(needs,dict) or set(needs)!=set(ROLES) or any(type(v) is not int or v<0 or v>2**63-1 for v in needs.values()):raise LabError('nonnegative bounded requirements for every role required')
    if any(type(v) is not int or not 0<=v<=2**63-1 for v in (memory_bytes,reserve_bytes)) or type(jobs) is not int or not 1<=jobs<=max(1,os.cpu_count() or 1):raise LabError('invalid resource limits')
    volumes={}
    for role in ROLES:
        p=existing_parent(paths[role]);identity=str(p.stat().st_dev);free=shutil.disk_usage(p).free
        row=volumes.setdefault(identity,{'filesystem_device':identity,'observed_at':str(p),'roles':[],
                                        'free_bytes':free,'required_bytes':0,'reserve_bytes':reserve_bytes})
        row['roles'].append(role);row['free_bytes']=min(row['free_bytes'],free);row['required_bytes']+=needs[role]
    for row in volumes.values():row['status']='PASS' if row['free_bytes']>=row['required_bytes']+reserve_bytes else 'BLOCKED'
    if available_memory is None:available_memory=memory_available()
    if available_memory is not None and (type(available_memory) is not int or not 0<=available_memory<=2**63-1):raise LabError('observed available memory must be bounded nonnegative integer bytes')
    # Keep a separate memory reserve; swap is not counted as available RAM.
    memory_status='UNKNOWN' if available_memory is None else ('PASS' if available_memory>=memory_bytes+GIB else 'BLOCKED')
    status='PASS' if all(r['status']=='PASS' for r in volumes.values()) and memory_status=='PASS' else 'BLOCKED'
    return {'schema':1,'status':status,'scope':'READ_ONLY_RESOURCE_ADMISSION','locations':paths,
            'filesystems':list(volumes.values()),'memory':{'available_bytes':available_memory,'required_bytes':memory_bytes,
            'reserve_bytes':GIB,'status':memory_status},'build_jobs':jobs,'cpu_count':os.cpu_count(),
            'resources_reserved':False,'host_mutations':False,'hardware_execution':'NOT_RUN',
            'limitations':['Point-in-time inspection; recheck immediately before allocating',
                           'Role requirements on the same filesystem are added, not admitted independently',
                           'Does not enforce process memory or cgroup limits; existing lab concurrency remains separate']}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for role in ROLES:p.add_argument('--'+role+'-bytes',type=int,default=0)
    p.add_argument('--memory-bytes',type=int,default=0);p.add_argument('--jobs',type=int,default=1)
    a=p.parse_args()
    try:print(json.dumps(plan(locations(),{r:getattr(a,r+'_bytes') for r in ROLES},memory_bytes=a.memory_bytes,jobs=a.jobs),indent=2))
    except (OSError,LabError) as e:p.exit(2,f'Build resources: {e}\n')


if __name__=='__main__':main()
