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


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('prefix',type=Path);args=parser.parse_args()
    prefix=args.prefix.absolute()
    try:
        if prefix.exists() or prefix.is_symlink() or prefix==ROOT or prefix.is_relative_to(ROOT):raise ValueError('new prefix outside the development repository required; existing installs preserved')
        if any(p.is_symlink() for p in prefix.parents):raise ValueError('prefix must not traverse symlinks')
        prefix.mkdir(parents=True,mode=0o700)
        source=prefix/'lib/vegarevive';source.mkdir(parents=True,mode=0o700)
        files={}
        for package in PACKAGES:
            for path in sorted((ROOT/package).rglob('*')):
                relative=path.relative_to(ROOT)
                if relative.parts[0]=='benchmarks' and len(relative.parts)>2:continue
                if any(part in ('analysis','reference','original','modified','__pycache__') for part in relative.parts):continue
                if not path.is_file() or path.is_symlink() or path.suffix not in ('.py','.sh','.json','.cpp','.hpp','.h','.cl','.comp','.txt','.cmake'):continue
                target=source/relative;target.parent.mkdir(parents=True,exist_ok=True)
                shutil.copyfile(path,target)
                target.chmod(0o700 if path.suffix=='.sh' else 0o600)
                files[str(relative)]=sha256(target.read_bytes()).hexdigest()
        (prefix/'bin').mkdir(mode=0o700)
        launcher=prefix/'bin/vegarevive'
        # Prefix discovery makes the source-only install relocatable. Runtime
        # binaries are separately acquired/registered on the target machine.
        launcher.write_text('#!/usr/bin/env python3\nimport pathlib,sys\nsys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/"lib/vegarevive"))\nfrom vegarevive.__main__ import main\nmain()\n')
        launcher.chmod(0o700)
        record={'source_commit':subprocess.check_output(['git','-C',str(ROOT),'rev-parse','HEAD'],text=True).strip(),
                'uncommitted_source':bool(subprocess.check_output(['git','-C',str(ROOT),'status','--porcelain','--untracked-files=no'])),
                'source_files':files,'runtime_binaries_included':False,'firmware_or_models_included':False,
                'hardware_certification':'NOT_RUN','uninstall':'Remove only this private prefix after stopping its managed jobs; retained model/state directories are separate.'}
        share=prefix/'share/vegarevive';share.mkdir(parents=True,mode=0o700)
        for name in ('FIRST_BOOT_RUNBOOK.md','RECOVERY.md'):
            path=ROOT/'docs'/name
            if path.is_file():shutil.copyfile(path,share/name)
        (prefix/'USAGE.md').write_text('# VegaRevive operator preview\n\nUse `bin/vegarevive doctor`, `devices`, `install --backend vulkan`, or `install --backend hip`.\nRegister an existing build using `install --backend hip --bin-dir PATH --library-dir PATH`.\nStart a local model using `serve --backend cpu --model /srv/models/model.gguf`; GPU serving also requires Stock board evidence.\nUse `status` and `stop` to manage a named instance. See each command with `--help`.\nOriginal-ROM backup and commissioning instructions are in `share/vegarevive/FIRST_BOOT_RUNBOOK.md`.\nNo firmware, model weights or third-party runtime binaries are bundled. This is not hardware certification.\n')
        (prefix/'INSTALLATION.json').write_text(json.dumps(record,indent=2,sort_keys=True)+'\n')
        print(json.dumps({'status':'INSTALLED','command':str(launcher),'manifest':str(prefix/'INSTALLATION.json')},indent=2))
    except (OSError,ValueError,subprocess.SubprocessError) as error:parser.exit(2,'Operator install: '+str(error)+'\n')


if __name__=='__main__':main()
