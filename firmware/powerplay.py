"""Preview named edits to known Vega 10 PowerPlay frequency fields."""

import argparse
import json
import re
from pathlib import Path

from firmware.parser import RomError
from firmware.parser.__main__ import read_rom

FREQUENCY = re.compile(r"(gfxclk|mclk|socclk)/entry\[(\d{1,2})\]/clock")


def powerplay(report):
    tables = (report["atom"] or {}).get("data_tables", [])
    for table in tables:
        if table["name"] == "powerplayinfo" and table["revision"] == [8, 1]:
            return table
    raise RomError("Vega 10 PowerPlay revision 8.1 not present")


def edit_plan(raw, report, path, value, expected):
    if not (match := FREQUENCY.fullmatch(path)):
        raise RomError("edit preview allows only explicit gfxclk, mclk, or socclk frequency records")
    name, position = match.groups()
    table = powerplay(report)
    children = {row["name"]: row for row in table["children"]}
    rows = {row["name"]: row for row in children.get(name, {}).get("children", [])}
    row = rows.get(f"entry[{int(position)}]")
    if not row or "clock" not in row["fields"]:
        raise RomError("record or frequency layout unavailable")
    field = row["fields"]["clock"]
    if field["value"] != expected or type(value) is not int or not 0 < value < 2**32 or value == expected:
        raise RomError("invalid proposed frequency or expected original value")
    proposed = value.to_bytes(field["size"], "little")
    offset = field["offset"]
    old = raw[offset:offset + field["size"]]
    changes = [{"offset": offset + i, "before": a, "after": b}
               for i, (a, b) in enumerate(zip(old, proposed)) if a != b]
    return {
        "patch_id": f"pp-{name}-{int(position)}-{expected}-{value}",
        "source_sha256": report["sha256"], "status": "EXPERIMENTAL", "flashable": False,
        "field": {**field, "original_value": expected, "proposed_value": value,
                  "structure_owner": path, "validation_status": "NOT_RUN"},
        "changes": changes,
        "reverse": [{"offset": c["offset"], "before": c["after"], "after": c["before"]}
                    for c in reversed(changes)],
        "dependencies": ["per-board physical identity", "SMU policy", "voltage index", "DPM ordering",
                         "validated electrical and thermal envelope"],
        "potential_consequences": ["clock request ignored", "throttling", "compute errors", "instability"],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("rom", type=Path)
    parser.add_argument("--field")
    parser.add_argument("--value", type=int, help="frequency in units of 10 kHz")
    parser.add_argument("--expected", type=int)
    args = parser.parse_args()
    try:
        raw, report = read_rom(args.rom)
        if args.field:
            result = edit_plan(raw, report, args.field, args.value, args.expected)
        elif args.value is not None or args.expected is not None:
            raise RomError("--value and --expected require --field")
        else:
            result = powerplay(report)
    except (OSError, RomError) as exc:
        parser.exit(2, f"PowerPlay error: {exc}\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
