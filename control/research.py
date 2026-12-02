"""Offline stability, AutoTune, placement and profile admission CLI."""

import argparse
import json
from pathlib import Path

from .autotune import power_ladder, rank_trials
from .cooling import advisory
from .profiles import NAMES, reviewed_profile
from .reservations import release, reserve
from .schedule import assign
from .stability import STAGES, assess
from .sysfs import ControlError, inventory


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    for name in ("stability", "autotune", "placement", "profile", "cooling", "power-ladder"):
        command = sub.add_parser(name)
        command.add_argument("input", type=Path)
        if name == "placement":
            command.add_argument("--inventory", type=Path)
        if name == "profile":
            command.add_argument("--fingerprint", required=True)
            command.add_argument("--name", choices=NAMES, required=True)
            command.add_argument("--output", type=Path)
    add = sub.add_parser("reserve")
    add.add_argument("input", type=Path)
    add.add_argument("--directory", type=Path, required=True)
    drop = sub.add_parser("release")
    drop.add_argument("reservation_id")
    drop.add_argument("--directory", type=Path, required=True)
    args = parser.parse_args()
    try:
        if args.command == "reserve":
            result = reserve(args.directory, inventory()["devices"], json.loads(args.input.read_text())["jobs"])
        elif args.command == "release":
            result = release(args.directory, args.reservation_id)
        elif args.command == "profile":
            result = reviewed_profile(args.fingerprint, args.name, args.input)
            if args.output:
                with args.output.open("x") as handle:
                    json.dump(result, handle, indent=2)
                    handle.write("\n")
        else:
            data = json.loads(args.input.read_text())
            if args.command == "placement":
                snapshot = json.loads(args.inventory.read_text()) if args.inventory else inventory()
                result = {"scope": "plan_only", "jobs": assign(snapshot["devices"], data["jobs"], data.get("occupied"))}
            elif args.command == "autotune":
                result = rank_trials(data["baseline"], data["trials"], data["objective"])
            elif args.command == "power-ladder":
                result = {"status": "EXPERIMENTAL", "caps_uW": power_ladder(**data)}
            elif args.command == "cooling":
                result = advisory(**data)
            elif data.get("stage") in STAGES:
                result = assess(data["samples"], data["stage"], data["temperature_maximum"])
            else:
                raise ValueError("unknown certification stage")
    except (ControlError, KeyError, OSError, TypeError, ValueError) as exc:
        parser.exit(2, f"Research input error: {exc}\n")
    print(json.dumps(result, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
