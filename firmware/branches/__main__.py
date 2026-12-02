"""Inventory firmware branches or produce strictly offline module plans."""

import argparse
import json
from pathlib import Path

from firmware.parser import RomError
from firmware.parser.__main__ import identity, read_rom

CATALOG = Path(__file__).with_name("catalog.json")


def plan(branch, modules, report, board):
    data = json.loads(CATALOG.read_text())
    entry = data["branches"][branch]
    found = identity(report)["pci_images"]
    if not found or any(f"{i['vendor_id']:04x}:{i['device_id']:04x}" != entry["pci_id"] for i in found):
        raise RomError(f"{branch} base has incompatible PCI image identity")
    if not report["atom"] or not report["atom"].get("data_directory"):
        raise RomError("missing supported ATOM directory")
    if not all(i["checksum"]["valid"] for i in report["pci_images"] if "checksum" in i):
        raise RomError("input PCI checksum failed")
    if report["psp"] and not report["psp"]["checksum"]["valid"]:
        raise RomError("input PSP directory checksum failed")
    return {
        "mode": "analysis_only", "branch": branch, "board_label": board,
        "base_sha256": report["sha256"],
        "reference_match": report["sha256"] == entry["reference_sha256"],
        "hardware_validation": "BLOCKED", "flashable": False,
        "modules": [{"id": name, "dependencies": data["modules"][name], "status": "NOT_RUN"}
                    for name in sorted(set(modules))],
        "required_before_construction": [
            "verified physical SPI backup and board revision",
            "matched capacity and verified integrity coverage",
            "reviewed module dependencies, byte diff, and hardware compatibility",
            "recovery rehearsal and explicit authorization",
        ],
    }


def main():
    catalog = json.loads(CATALOG.read_text())
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    commands.add_parser("list")
    prepare = commands.add_parser("plan")
    prepare.add_argument("branch", choices=catalog["branches"])
    prepare.add_argument("rom", type=Path)
    prepare.add_argument("--board", required=True)
    prepare.add_argument("--module", action="append", choices=catalog["modules"], required=True)
    args = parser.parse_args()
    try:
        if args.action == "plan":
            _, report = read_rom(args.rom)
            catalog = plan(args.branch, args.module, report, args.board)
    except (OSError, RomError) as exc:
        parser.exit(2, f"Branch error: {exc}\n")
    print(json.dumps(catalog, indent=2))


if __name__ == "__main__":
    main()
