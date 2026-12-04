"""Inspect and match Windows GPU driver packages offline."""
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
    fetch = commands.add_parser("fetch")
    known=[r["id"] for r in json.loads(Path(__file__).with_name("candidates.json").read_text())["candidates"]]
    historical=Path(__file__).with_name("historical-lock.json")
    if historical.is_file():
        known.extend(r["id"] for r in json.loads(historical.read_text())["packages"])
    fetch.add_argument("candidate", choices=known)
    fetch.add_argument("directory", type=Path)
    args = parser.parse_args()
    try:
        if args.action == "fetch":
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
