"""Isolated, version-pinned REA/Ghidra environment for offline firmware analysis.

No client registration, global Java setting or existing tool installation is
changed. Targets are read by Ghidra, never executed or flashed.
"""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path,PurePosixPath
import shutil
import signal
import stat
import subprocess
import tempfile
from urllib.request import urlopen
import zipfile
from rocm.lab import LabError,ensure_outside_repo,hash_file

VERSION='12.1.4'
REA_VERSION='6.7.0'
ARCHIVE='ghidra_12.1.4_PUBLIC_20260921.zip'
URL='https://github.com/NationalSecurityAgency/ghidra/releases/download/Ghidra_12.1.4_build/'+ARCHIVE
BYTES=569649598
DIGEST='ddac49f903da9d5bac833e5cc79395098b9c33cfd3279be5f31bd00387d2d4db'
ROOT_MEMBER='ghidra_12.1.4_PUBLIC'
MAX_EXPANDED=2*1024**3
MAX_EVIDENCE=16*1024**2


def execute(command, *, env, stdout, stderr, timeout=300):
    """Run one owned analysis process group and reap it after interruption.

    The public CLI starts Java as a child. Killing only the CLI on a timeout
    would leave its analysis running after this wrapper reports failure.
    """
    if os.name!='posix':raise LabError('isolated analysis process-group supervision requires POSIX')
    with subprocess.Popen(command,env=env,stdout=stdout,stderr=stderr,start_new_session=True) as child:
        try:
            return child.wait(timeout=timeout)
        except BaseException:
            try:os.killpg(child.pid,signal.SIGTERM)
            except ProcessLookupError:pass
            try:child.wait(timeout=2)
            except subprocess.TimeoutExpired:pass
            # The CLI can exit while a descendant ignores SIGTERM. Always
            # finish the owned group, even when waiting for the CLI succeeded.
            try:os.killpg(child.pid,signal.SIGKILL)
            except ProcessLookupError:pass
            child.wait()
            raise


def validate_output(path,operation,*,target_sha256=None,procedure=None):
    """Validate the requested typed result, without granting hardware authority."""
    if path.is_symlink() or not path.is_file() or not 0<path.stat().st_size<=MAX_EVIDENCE:
        raise LabError('bounded regular REA evidence required')
    with path.open('rb') as stream:raw_bytes=stream.read(MAX_EVIDENCE+1)
    if len(raw_bytes)>MAX_EVIDENCE:raise LabError('REA evidence grew beyond resource budget')
    evidence=json.loads(raw_bytes)
    if not isinstance(evidence,dict):raise LabError('typed REA JSON evidence required')
    if operation=='doctor':
        scope=evidence.get('scope');identity=evidence.get('identity');providers=evidence.get('providerInspections')
        if (evidence.get('healthy') is not True or not isinstance(scope,dict) or scope.get('providers')!=['ghidra']
                or not isinstance(identity,dict) or identity.get('cli_package_version')!=REA_VERSION or not isinstance(providers,list)):
            raise LabError('REA doctor did not establish requested provider readiness')
        selected=[row for row in providers if isinstance(row,dict) and row.get('id')=='ghidra']
        if len(selected)!=1:raise LabError('one requested Ghidra provider inspection required')
        row=selected[0];checks=row.get('checks')
        if (row.get('configured') is not True or row.get('available') is not True or row.get('providerVersion')!=VERSION
                or not isinstance(checks,list) or not checks or any(not isinstance(c,dict) or c.get('ok') is not True for c in checks)):
            raise LabError('Ghidra provider version or readiness checks failed')
        return {'status':'PASS','kind':'REQUESTED_PROVIDER_READINESS','ghidra_version':VERSION,'provider_checks':len(checks)}
    if operation!='decompile':raise LabError('unsupported offline analysis operation')
    provider=evidence.get('provider');subject=evidence.get('subject');parameters=evidence.get('parameters')
    profile=evidence.get('analysis_profile');raw=evidence.get('raw_result');normalized=evidence.get('normalized_result')
    if (evidence.get('predicate_type')!='rea.analysis' or evidence.get('operation')!='procedure_pseudo_code'
            or not isinstance(evidence.get('evidence_id'),str) or not evidence['evidence_id'].strip()
            or not isinstance(provider,dict) or provider.get('id')!='ghidra' or provider.get('version')!=VERSION
            or not isinstance(profile,dict) or profile.get('provider')!=provider
            or not isinstance(subject,dict) or not isinstance(subject.get('digest'),dict)
            or not isinstance(target_sha256,str) or subject['digest'].get('sha256')!=target_sha256
            or not isinstance(parameters,dict) or parameters.get('procedure')!=procedure
            or not isinstance(raw,dict) or not isinstance(raw.get('value'),str) or not raw['value'].strip()
            or not isinstance(normalized,str) or not normalized.strip()):
        raise LabError('REA decompilation evidence does not match requested provider, subject and procedure')
    return {'status':'PASS','kind':'SUBJECT_BOUND_PROCEDURE_PSEUDOCODE','ghidra_version':VERSION,
            'subject_sha256':target_sha256,'pseudocode_characters':len(normalized)}


def external(value):
    path=Path(value).absolute()
    if any(p.is_symlink() for p in (path,*path.parents)):raise LabError('isolated output cannot traverse symbolic links')
    return ensure_outside_repo(path)


def verify_archive(path):
    if path.is_symlink() or not path.is_file() or path.stat().st_size!=BYTES or hash_file(path)!=DIGEST:raise LabError('official Ghidra archive size/digest differs')


def acquire(cache):
    cache=external(cache);cache.mkdir(mode=0o700,parents=True,exist_ok=True);target=cache/ARCHIVE
    if target.exists():verify_archive(target);return target
    if shutil.disk_usage(cache).free<BYTES+1024**3:raise LabError('Ghidra acquisition disk reserve blocked')
    with tempfile.TemporaryDirectory(dir=cache) as t:
        candidate=Path(t)/ARCHIVE
        with urlopen(URL,timeout=45) as reply,candidate.open('xb') as output:
            if reply.status!=200 or not reply.geturl().startswith('https://'):raise LabError('official release acquisition failed')
            total=0
            while block:=reply.read(1024**2):
                total+=len(block)
                if total>BYTES:raise LabError('Ghidra archive exceeds locked size')
                output.write(block)
        verify_archive(candidate);os.link(candidate,target)
    return target


def safe_zip_members(archive):
    members=archive.infolist();seen=set();total=0
    for member in members:
        name=member.filename;path=PurePosixPath(name);mode=member.external_attr>>16
        if not name or path.is_absolute() or '..' in path.parts or '\\' in name or not path.parts or path.parts[0]!=ROOT_MEMBER or name in seen or stat.S_ISLNK(mode):raise LabError('unsafe Ghidra archive member')
        if member.flag_bits&1 or member.file_size<0 or stat.S_IFMT(mode) not in (0,stat.S_IFREG,stat.S_IFDIR):raise LabError('encrypted or special Ghidra archive member')
        seen.add(name);total+=member.file_size
        if total>MAX_EXPANDED or len(seen)>60000:raise LabError('Ghidra expansion exceeds resource budget')
    return members,total


def stage(archive,destination,java_home,rea):
    verify_archive(archive);destination=external(destination);java_home=Path(java_home).resolve();rea=Path(rea).absolute()
    if destination.exists():raise LabError('new isolated Ghidra environment required')
    if not (java_home/'bin/javac').is_file() or not rea.is_file():raise LabError('explicit existing full JDK and public REA launcher required')
    observed=subprocess.check_output([str(rea),'--version'],text=True,timeout=20).strip()
    if observed!=REA_VERSION:raise LabError('REA6.7.0 public launcher required')
    with zipfile.ZipFile(archive) as source:
        members,total=safe_zip_members(source)
        if shutil.disk_usage(destination.parent).free<total+1024**3:raise LabError('Ghidra expansion disk reserve blocked')
        with tempfile.TemporaryDirectory(dir=destination.parent) as t:
            candidate=Path(t)/'environment';candidate.mkdir(mode=0o700)
            for member in members:
                target=candidate/member.filename
                if member.is_dir():target.mkdir(parents=True,exist_ok=True);continue
                target.parent.mkdir(parents=True,exist_ok=True)
                with source.open(member) as stream,target.open('xb') as output:shutil.copyfileobj(stream,output,1024**2)
                target.chmod(0o755 if member.external_attr>>16&0o111 else 0o644)
            properties=(candidate/ROOT_MEMBER/'Ghidra/application.properties').read_text()
            if f'application.version={VERSION}\n' not in properties:raise LabError('extracted Ghidra version differs')
            manifest={'schema':1,'scope':'ISOLATED_REA_GHIDRA_ENVIRONMENT','ghidra_version':VERSION,'rea_version':REA_VERSION,
                      'archive_url':URL,'archive_sha256':DIGEST,'published_digest_source':'Official GitHub release asset digest',
                      'ghidra_relative_path':ROOT_MEMBER,'java_home':str(java_home),'rea_launcher':str(rea),
                      'java_binary_sha256':hash_file(java_home/'bin/java'),'rea_launcher_sha256':hash_file(rea.resolve()),
                      'expanded_bytes':total,'members':len(members),'max_heap':'768M','client_configuration_changed':False,
                      'existing_installations_changed':False,'firmware_execution':'NOT_RUN','hardware_write_authority':False}
            (candidate/'ENVIRONMENT.json').write_text(json.dumps(manifest,indent=2)+'\n')
            candidate.rename(destination)
    return manifest


def environment(directory,tmp):
    directory=external(directory);manifest_path=directory/'ENVIRONMENT.json'
    if manifest_path.is_symlink() or manifest_path.stat().st_size>65536:raise LabError('bounded environment manifest required')
    manifest=json.loads(manifest_path.read_text())
    if manifest.get('schema')!=1 or manifest.get('archive_sha256')!=DIGEST or manifest.get('ghidra_relative_path')!=ROOT_MEMBER or manifest.get('rea_version')!=REA_VERSION:raise LabError('unsupported isolated environment')
    java=Path(manifest['java_home'])/'bin/java';rea=Path(manifest['rea_launcher'])
    if hash_file(java)!=manifest['java_binary_sha256'] or hash_file(rea.resolve())!=manifest['rea_launcher_sha256']:raise LabError('JDK or REA launcher identity changed')
    env=dict(os.environ)
    for key in ('JAVA_TOOL_OPTIONS','_JAVA_OPTIONS','JDK_JAVA_OPTIONS','GHIDRA_USER_HOME','GHIDRA_MAXMEM'):
        env.pop(key,None)
    env.update(GHIDRA_INSTALL_DIR=str(directory/ROOT_MEMBER),JAVA_HOME=manifest['java_home'],
               GHIDRA_HEADLESS_MAXMEM='768M',TMPDIR=str(tmp))
    return manifest,env


def run(directory,output,operation,target=None,procedure=None):
    if operation not in ('doctor','decompile','mcp'):raise LabError('unsupported offline analysis operation')
    output=external(output)
    if output.exists():raise LabError('new analysis evidence directory required')
    output.mkdir(mode=0o700);tmp=output/'tmp';tmp.mkdir(mode=0o700)
    manifest,env=environment(directory,tmp);command=[manifest['rea_launcher']]
    if operation=='doctor':command+=['doctor','--provider','ghidra','--format','json']
    else:
        if target is None or procedure is None or Path(target).is_symlink() or not Path(target).is_file():raise LabError('explicit regular firmware fixture and procedure required')
        if operation=='mcp':
            command=['node',str(Path(__file__).with_name('rea_mcp.mjs')),manifest['rea_launcher'],str(Path(target).absolute()),procedure,str(output)]
        else:command+=['decompile',str(Path(target).absolute()),'--procedure',procedure,'--provider','ghidra','--format','json']
    before=hash_file(Path(target)) if target is not None else None
    stdout_name='stdout.log' if operation=='mcp' else 'evidence.json'
    execution_error=None;exit_code=None
    with (output/stdout_name).open('xb') as stdout,(output/'stderr.log').open('xb') as stderr:
        try:exit_code=execute(command,env=env,stdout=stdout,stderr=stderr)
        except (OSError,LabError,subprocess.SubprocessError) as error:
            execution_error={'kind':'PROCESS_TIMEOUT' if isinstance(error,subprocess.TimeoutExpired) else 'PROCESS_FAILURE',
                             'exception_type':type(error).__name__}
    try:input_unchanged=target is None or hash_file(Path(target))==before
    except OSError:input_unchanged=False
    validation_error=None;validation=None
    if not input_unchanged:validation_error='analysis input changed'
    elif exit_code==0:
        try:validation=validate_output(output/'evidence.json','decompile' if operation=='mcp' else operation,target_sha256=before,procedure=procedure)
        except (OSError,ValueError,LabError) as error:validation_error=str(error)
    def journal_digest(name):
        path=output/name
        if path.is_symlink() or not path.is_file() or path.stat().st_size>MAX_EVIDENCE:return None
        return hash_file(path)
    result={'schema':1,'status':'PASS' if exit_code==0 and validation_error is None else 'FAIL','scope':'REA_OFFLINE_ANALYSIS' if operation!='doctor' else 'ISOLATED_PROVIDER_READINESS',
            'exit_code':exit_code,'command':command,'target_sha256':before,'ghidra_version':VERSION,'rea_version':REA_VERSION,
            'evidence_sha256':journal_digest('evidence.json'),'stderr_sha256':journal_digest('stderr.log'),
            'stdout_sha256':journal_digest(stdout_name),'execution_error':execution_error,'input_unchanged':input_unchanged,
            'output_validation':validation if validation is not None else {'status':'FAIL' if validation_error else 'NOT_RUN',
                                                                        'reason':validation_error or 'process did not complete successfully'},
            'firmware_execution':'NOT_RUN','hardware_write_authority':False,'client_configuration_changed':False}
    (output/'RUN.json').write_text(json.dumps(result,indent=2)+'\n')
    if execution_error is not None or exit_code:raise LabError('REA analysis failed; preserve evidence directory for diagnostics')
    if validation_error:raise LabError('REA returned invalid evidence; preserve evidence directory for diagnostics')
    return result


def main():
    p=argparse.ArgumentParser(description=__doc__);sub=p.add_subparsers(dest='action',required=True)
    a=sub.add_parser('acquire');a.add_argument('cache',type=Path)
    a=sub.add_parser('stage');a.add_argument('archive',type=Path);a.add_argument('destination',type=Path);a.add_argument('--java-home',required=True,type=Path);a.add_argument('--rea',required=True,type=Path)
    for name in ('doctor','decompile','mcp'):
        a=sub.add_parser(name);a.add_argument('environment',type=Path);a.add_argument('--output',required=True,type=Path)
        if name!='doctor':a.add_argument('target',type=Path);a.add_argument('--procedure',required=True)
    a=p.parse_args()
    try:
        if a.action=='acquire':result={'path':str(acquire(a.cache)),'sha256':DIGEST,'status':'PASS'}
        elif a.action=='stage':result=stage(a.archive,a.destination,a.java_home,a.rea)
        else:result=run(a.environment,a.output,a.action,getattr(a,'target',None),getattr(a,'procedure',None))
        print(json.dumps(result,indent=2))
    except (OSError,ValueError,LabError,zipfile.BadZipFile,subprocess.SubprocessError) as error:p.exit(2,f'Isolated REA: {error}\n')


if __name__=='__main__':main()
