"""Inspect Windows GPU driver packages and install a verified driver on a live MI25."""
import argparse
import json
from pathlib import Path
from . import package


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--extractor", type=Path, help="trusted standalone 7zz executable for EXE/CAB")
    commands = parser.add_subparsers(dest="action", required=True)
    for name in ("inspect", "match", "compare"):
        p = commands.add_parser(name)
        p.add_argument("package", type=Path)
        if name == "match":
            p.add_argument("hardware_id")
        elif name == "compare":
            p.add_argument("other", type=Path)
    commands.add_parser("report")
    setup=commands.add_parser('setupapi');setup.add_argument('log',type=Path);setup.add_argument('--instance-id')
    catalog=commands.add_parser('catalog-detail');catalog.add_argument('html',type=Path)
    ranking=commands.add_parser('rank-known');ranking.add_argument('diagnostic',type=Path);ranking.add_argument('--instance-id',required=True)
    qualify=commands.add_parser('qualify');qualify.add_argument('package',type=Path);qualify.add_argument('diagnostic',type=Path)
    qualify.add_argument('--instance-id',required=True);qualify.add_argument('--signature',type=Path,action='append',default=[])
    install = commands.add_parser('install', help='install an original signed driver on a present native MI25')
    install.add_argument('--cache', type=Path, required=True)
    install.add_argument('--output', type=Path, required=True, help='new directory for installation state and errors')
    install.add_argument('--instance-id', help='required when Windows sees more than one native MI25')
    install.add_argument('--signtool', type=Path, help='Windows SDK SignTool executable')
    install.add_argument('--replace-working-driver', action='store_true')
    uninstall = commands.add_parser('uninstall', help='restore the earlier driver binding on one native MI25')
    uninstall.add_argument('installation', type=Path, help='installation.json created by install')
    uninstall.add_argument('--output', type=Path, required=True, help='new directory for removal state and errors')
    fetch = commands.add_parser("fetch")
    known=[r["id"] for r in json.loads(Path(__file__).with_name("candidates.json").read_text())["candidates"]]
    historical=Path(__file__).with_name("historical-lock.json")
    if historical.is_file():
        known.extend(r["id"] for r in json.loads(historical.read_text())["packages"])
    research=Path(__file__).with_name("research-manifest.json")
    if research.is_file():
        known.extend(r["id"] for r in json.loads(research.read_text())["packages"])
    fetch.add_argument("candidate", choices=known)
    fetch.add_argument("directory", type=Path)
    args = parser.parse_args()
    try:
        if args.action=='catalog-detail':
            from .catalog import detail
            if args.html.is_symlink() or args.html.stat().st_size>1024**2:raise ValueError('bounded regular Catalog HTML snapshot required')
            report=detail(args.html.read_bytes())
        elif args.action=='setupapi':
            from .setupapi import parse,MAX_BYTES
            if args.log.is_symlink() or args.log.stat().st_size>MAX_BYTES:raise ValueError('bounded regular SetupAPI snapshot required')
            report=parse(args.log.read_bytes(),instance_id=args.instance_id)
        elif args.action in ('rank-known','qualify'):
            from .qualification import captured,known,rank
            if args.diagnostic.is_symlink() or args.diagnostic.stat().st_size>8*1024**2:raise ValueError('bounded regular diagnostic JSON required')
            identity,target=captured(json.loads(args.diagnostic.read_text()),args.instance_id)
            if args.action=='rank-known':report=known(identity,target)
            else:
                from .research import inspect
                source=inspect(args.package,args.extractor);signatures=[]
                for p in args.signature:
                    if p.is_symlink() or p.stat().st_size>8*1024**2:raise ValueError('bounded regular signature evidence JSON required')
                    signatures.append(json.loads(p.read_text()))
                report=rank([{'id':args.package.name,'report':source}],identity,target,signatures)
        elif args.action == 'install':
            from .install import install
            report = install(args.cache, args.output, instance=args.instance_id, extractor=args.extractor,
                             signtool=args.signtool, replace=args.replace_working_driver)
        elif args.action == 'uninstall':
            from .install import uninstall
            report = uninstall(args.installation, args.output)
        elif args.action == "fetch":
            from .acquire import fetch
            report = {"path": str(fetch(args.candidate, args.directory)), "status": "PASS", "scope": "pinned archive digest"}
        elif args.action == "report":
            report = json.loads(Path(__file__).with_name("candidates.json").read_text())
        else:
            report = package.inspect(args.package, args.extractor)
            if args.action == "match":
                report = package.match(report, args.hardware_id)
            elif args.action == "compare":
                report = package.compare(report, package.inspect(args.other, args.extractor))
        print(json.dumps(report, indent=2))
    except (ValueError, KeyError, TypeError, OSError) as exc:
        parser.exit(2, f"Windows package: {exc}\n")


if __name__ == "__main__":
    main()
