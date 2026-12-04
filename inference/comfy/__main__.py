import argparse
import json
from pathlib import Path
from .planner import lock,plan,workflow


def main():
    p=argparse.ArgumentParser(description='Optional ComfyUI source, model planning and bounded benchmark observations.')
    s=p.add_subparsers(dest='action',required=True)
    s.add_parser('audit')
    for name in ('plan','workflow'):
        c=s.add_parser(name);c.add_argument('configuration',type=Path)
    c=s.add_parser('stage-source');c.add_argument('archive',type=Path);c.add_argument('destination',type=Path)
    c=s.add_parser('install-node');c.add_argument('source',type=Path)
    c=s.add_parser('cpu-smoke');c.add_argument('--python',type=Path,required=True);c.add_argument('--source',type=Path,required=True);c.add_argument('--output',type=Path,required=True)
    c=s.add_parser('models');c.add_argument('directory',type=Path);c.add_argument('names',nargs='+')
    c.add_argument('--download-models',action='store_true');c.add_argument('--license-reviewed',action='store_true');c.add_argument('--budget-bytes',type=int,default=0)
    c=s.add_parser('observe');c.add_argument('--endpoint',required=True);c.add_argument('--prompt-id',required=True);c.add_argument('--timeout',type=int,default=60)
    c=s.add_parser('validate-media');c.add_argument('path',type=Path)
    for name in ('width','height','frames'):c.add_argument('--'+name,type=int,required=True)
    a=p.parse_args()
    try:
        if a.action=='audit':result=lock()
        elif a.action in ('plan','workflow'):
            if a.configuration.is_symlink() or a.configuration.stat().st_size>65536:raise ValueError('bounded regular configuration required')
            result=(plan if a.action=='plan' else workflow)(json.loads(a.configuration.read_text()))
        elif a.action=='stage-source':
            from .source import stage
            result=stage(a.archive,a.destination)
        elif a.action=='install-node':
            from .source import install_node
            result=install_node(a.source)
        elif a.action=='cpu-smoke':
            from .smoke import run
            result=run(a.python,a.source,a.output)
        elif a.action=='models':
            from .models import acquire
            result=acquire(a.directory,a.names,download_models=a.download_models,license_reviewed=a.license_reviewed,budget_bytes=a.budget_bytes)
        elif a.action=='observe':
            from .benchmark import observe
            result=observe(a.endpoint,a.prompt_id,timeout=a.timeout)
        else:
            from .benchmark import media
            result=media(a.path,width=a.width,height=a.height,frames=a.frames)
        print(json.dumps(result,indent=2,allow_nan=False))
    except (ValueError,KeyError,TypeError,OSError,RuntimeError) as exc:p.exit(2,f'ComfyUI integration: {exc}\n')

if __name__=='__main__':main()
