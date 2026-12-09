"""Install source-only operational tools into a new private user prefix."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import subprocess

ROOT=Path(__file__).resolve().parents[1]
PACKAGES=('vegarevive','control','compute','firmware','hip','inference','validation','rocm','kernels','sdk','benchmarks')
VRAM_FILES = ('gfx900-vram', 'SOURCE-SHA256', 'SHA256SUMS')


def verify_vram(build):
    binary, sources, checksums = (build / name for name in VRAM_FILES)
    if any(path.is_symlink() or not path.is_file() for path in (binary, sources, checksums)):
        raise ValueError('select a compiled VegaRevive VRAM build with its two checksum files')
    if not 0 < binary.stat().st_size <= 32 * 1024**2 or any(
            path.stat().st_size > 1024 for path in (sources, checksums)):
        raise ValueError('VRAM executable or checksum files exceed their bounds')
    expected = [sha256((ROOT / name).read_bytes()).hexdigest() for name in ('hip/vram.cpp', 'hip/collector_common.hpp')]
    if sources.read_text().splitlines() != expected or checksums.read_text().split() != [
            sha256(binary.read_bytes()).hexdigest(), binary.name]:
        raise ValueError('VRAM executable or its sources differ from the recorded build')
    import sys
    sys.path.insert(0, str(ROOT))
    from rocm.inventory import linked_library
    if set(linked_library(binary)['architectures']) != {'gfx900'}:
        raise ValueError('the VRAM executable must contain native gfx900 kernels')
    dynamic = subprocess.check_output(['readelf', '-d', str(binary)], text=True)
    if any(tag in dynamic for tag in ('(RUNPATH)', '(RPATH)')) or '[libamdhip64.so.7]' not in dynamic:
        raise ValueError('VRAM executable must resolve HIP via the isolated runtime without a baked-in library path')
    return {name: sha256((build / name).read_bytes()).hexdigest() for name in VRAM_FILES}


def uninstall(prefix):
    manifest = prefix / 'INSTALLATION.json'
    source = prefix / 'lib/vegarevive'
    if (prefix.is_symlink() or not prefix.is_dir() or prefix.stat().st_uid != os.geteuid()
            or prefix.stat().st_mode & 0o077 or manifest.is_symlink() or not manifest.is_file()
            or manifest.stat().st_size > 4 * 1024**2 or not source.is_dir()):
        raise ValueError('an owned private operator prefix with INSTALLATION.json is required')
    record = json.loads(manifest.read_text())
    paths = {'INSTALLATION.json', 'bin/vegarevive', 'bin/vegarevive-uninstall', 'USAGE.md',
             'lib/vegarevive/scripts/install-operator.py',
             'share/vegarevive/FIRST_BOOT_RUNBOOK.md', 'share/vegarevive/RECOVERY.md'}
    if set(record.get('vram_files', {})) == set(VRAM_FILES):
        paths.update('share/vegarevive/vram/' + name for name in VRAM_FILES)
    for name in record['source_files']:
        relative = Path(name)
        if relative.is_absolute() or '..' in relative.parts or relative.parts[0] not in PACKAGES:
            raise ValueError('invalid installed source path')
        paths.add((source.relative_to(prefix) / relative).as_posix())
    directories = {directory.as_posix() for name in paths for directory in Path(name).parents}
    for path in prefix.rglob('*'):
        name = path.relative_to(prefix).as_posix()
        if path.is_symlink():
            raise ValueError('unexpected link in operator prefix: ' + name)
        if name in (directories if path.is_dir() else paths):
            continue
        # Older operator launchers allowed Python to create these caches.
        if path.is_relative_to(source) and '__pycache__' in path.relative_to(source).parts:
            if (path.is_dir() and path.name == '__pycache__') or (path.is_file() and path.suffix == '.pyc'):
                continue
        if path.is_dir() and name.startswith('lib/vegarevive/') and not any(path.iterdir()):
            continue
        raise ValueError('move unrecognized content outside the operator prefix: ' + name)
    for process in Path('/proc').iterdir():
        if not process.name.isdecimal():
            continue
        try:
            if process.stat().st_uid != os.geteuid():
                continue
            working = (process / 'cwd').readlink()
        except OSError:
            continue
        if working.is_relative_to(prefix):
            raise ValueError('stop processes using this operator prefix before removing it')
    shutil.rmtree(prefix)
    return {'status': 'UNINSTALLED', 'prefix': str(prefix), 'runtime_and_models': 'RETAINED'}


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('prefix',type=Path)
    parser.add_argument('--uninstall',action='store_true')
    parser.add_argument('--vram-build',type=Path,help='include a compiled native gfx900 VRAM tester')
    args=parser.parse_args()
    prefix=args.prefix.absolute()
    try:
        if any(p.is_symlink() for p in prefix.parents):raise ValueError('prefix must not traverse symlinks')
        if args.uninstall:
            if (ROOT / '.git').exists() and (ROOT.is_relative_to(prefix) or prefix.is_relative_to(ROOT)):
                raise ValueError('operator prefix must be independent of the development repository')
            print(json.dumps(uninstall(prefix), indent=2))
            return
        if prefix == ROOT or prefix.is_relative_to(ROOT) or ROOT.is_relative_to(prefix):
            raise ValueError('operator prefix must be independent of the development repository')
        if prefix.exists() or prefix.is_symlink():raise ValueError('new private prefix required; existing installs preserved')
        tracked = subprocess.check_output(['git','-C',str(ROOT),'ls-files','-z','--',*PACKAGES]).split(b'\0')
        sources = sorted(Path(os.fsdecode(name)) for name in tracked if name)
        vram_files = verify_vram(args.vram_build) if args.vram_build else {}
        prefix.mkdir(parents=True,mode=0o700)
        source=prefix/'lib/vegarevive';source.mkdir(parents=True,mode=0o700)
        files={}
        for relative in sources:
            path = ROOT / relative
            if relative.parts[0]=='benchmarks' and len(relative.parts)>2:continue
            if any(part in ('analysis','reference','original','modified','__pycache__') for part in relative.parts):continue
            if not path.is_file() or any(parent.is_symlink() for parent in (path,*path.parents)) or path.suffix not in ('.py','.sh','.json','.cpp','.hpp','.h','.cl','.comp','.txt','.cmake','.cuh'):continue
            target=source/relative;target.parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(path,target)
            target.chmod(0o700 if path.suffix=='.sh' else 0o600)
            files[str(relative)]=sha256(target.read_bytes()).hexdigest()
        (prefix/'bin').mkdir(mode=0o700)
        launcher=prefix/'bin/vegarevive'
        # Prefix discovery makes the source-only install relocatable. Runtime
        # binaries are separately acquired/registered on the target machine.
        launcher.write_text('#!/usr/bin/env python3\nimport pathlib,sys\nsys.dont_write_bytecode=True\nsys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/"lib/vegarevive"))\nfrom vegarevive.__main__ import main\nmain()\n')
        launcher.chmod(0o700)
        (source/'scripts').mkdir(mode=0o700)
        shutil.copyfile(__file__,source/'scripts/install-operator.py')
        uninstaller=prefix/'bin/vegarevive-uninstall'
        uninstaller.write_text('#!/usr/bin/env python3\nimport os,pathlib,sys\nprefix=pathlib.Path(__file__).resolve().parents[1]\n'
                               'os.execv(sys.executable,[sys.executable,str(prefix/"lib/vegarevive/scripts/install-operator.py"),'
                               '"--uninstall",str(prefix)])\n')
        uninstaller.chmod(0o700)
        record={'source_commit':subprocess.check_output(['git','-C',str(ROOT),'rev-parse','HEAD'],text=True).strip(),
                'uncommitted_source':bool(subprocess.check_output(['git','-C',str(ROOT),'status','--porcelain','--untracked-files=no'])),
                'source_files':files,'runtime_binaries_included':False,'firmware_or_models_included':False,
                'hardware_certification':'NOT_RUN','uninstall':'bin/vegarevive-uninstall','vram_files':vram_files}
        share=prefix/'share/vegarevive';share.mkdir(parents=True,mode=0o700)
        if vram_files:
            destination = share / 'vram'
            destination.mkdir(mode=0o700)
            for name, expected in vram_files.items():
                target = destination / name
                shutil.copyfile(args.vram_build / name, target)
                if sha256(target.read_bytes()).hexdigest() != expected:
                    raise ValueError('VRAM build changed during packaging')
                target.chmod(0o700 if name == 'gfx900-vram' else 0o600)
        for name in ('FIRST_BOOT_RUNBOOK.md','RECOVERY.md'):
            path=ROOT/'docs'/name
            if path.is_file():shutil.copyfile(path,share/name)
        (prefix/'USAGE.md').write_text('# VegaRevive operator preview\n\nUse `bin/vegarevive doctor`, `devices`, `install --backend vulkan`, or `install --backend hip`.\nRegister an existing build using `install --backend hip --bin-dir PATH --library-dir PATH`.\nStart a local model using `serve --backend cpu --model /srv/models/model.gguf`; GPU serving also requires Stock board evidence.\nUse `status` and `stop` to manage a named instance. See each command with `--help`.\nOriginal-ROM backup and commissioning instructions are in `share/vegarevive/FIRST_BOOT_RUNBOOK.md`.\nNo firmware, model weights or third-party runtime binaries are bundled. This is not hardware certification.\n')
        (prefix/'INSTALLATION.json').write_text(json.dumps(record,indent=2,sort_keys=True)+'\n')
        print(json.dumps({'status':'INSTALLED','command':str(launcher),'manifest':str(prefix/'INSTALLATION.json')},indent=2))
    except (OSError,ValueError,subprocess.SubprocessError) as error:parser.exit(2,'Operator install: '+str(error)+'\n')


if __name__=='__main__':main()
