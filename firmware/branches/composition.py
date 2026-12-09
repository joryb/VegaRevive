"""Dependency solver for analysis-only Stock, Pro and Hybrid module specifications."""

import argparse
import json
from pathlib import Path

from .__main__ import CATALOG, plan
from ..parser import RomError
from ..parser.__main__ import identity, read_rom

TOGETHER = (
    {"gop", "minidp"},
    {"powerplay", "voltage", "core_clock", "hbm_clock", "soc_clock"},
    {"thermal", "fan"},
)


def compose(branch, board, base, modules, donors):
    catalog = json.loads(CATALOG.read_text())
    if branch not in catalog["branches"] or not isinstance(board, str) or not board.strip():
        raise RomError("known branch and nonempty target board required")
    if not isinstance(modules, dict) or not modules or set(modules) - catalog["modules"].keys():
        raise RomError("specify known module names and their donor aliases")
    if any(not isinstance(d, str) or d not in donors for d in modules.values()):
        raise RomError("every selected module must name a supplied donor ROM")
    root = plan(branch, modules, base, board)
    donor_rows = {}
    for label in sorted(set(modules.values())):
        rom = donors[label]
        identity_row = identity(rom)
        found = identity_row["pci_images"]
        if not found or not all(x["vendor_id"] == 0x1002 and x["device_id"] in (0x6860, 0x6861) for x in found):
            raise RomError(f"donor {label} is outside the Vega 10 board-identity scope")
        if any(not image["checksum"]["valid"] for image in rom["pci_images"] if "checksum" in image) or (
                rom["psp"] and not rom["psp"]["checksum"]["valid"]):
            raise RomError(f"donor {label} fails a verified checksum")
        donor_rows[label] = {"sha256": rom["sha256"], "identity": identity_row}
    blockers = []
    for label,row in donor_rows.items():
        quarantined=catalog.get('quarantined_sources',{}).get(row['sha256'])
        if quarantined:
            blockers.append({'modules':sorted(m for m,d in modules.items() if d==label),
                             'reason':'quarantined donor: '+quarantined['reason']})
    for group in TOGETHER:
        present = set(modules) & group
        if len({donors[modules[m]]["sha256"] for m in present}) > 1:
            blockers.append({"modules": sorted(present), "reason": "mixed donor revisions within a coupled module group"})
    selected = set(modules)
    order, visited = [], set()

    def visit(module, path):
        if module in path:
            raise RomError("module dependency cycle")
        if module in visited:
            return
        for needed in catalog["modules"][module]:
            if needed in selected:
                visit(needed, path | {module})
        visited.add(module)
        order.append(module)

    for name in sorted(modules):
        visit(name, set())
    for module in order:
        for required in catalog["modules"][module]:
            if required not in selected:
                blockers.append({"modules": [module], "reason": f"unverified dependency: {required}"})
    if "gop" in selected:
        donor = donors[modules["gop"]]
        drivers = [x for x in identity(donor)["pci_images"] if x["code_type"] == 3]
        expected = identity(base)["pci_images"][0]
        if not drivers:
            blockers.append({"modules": ["gop"], "reason": "donor lacks a PCI EFI image"})
        elif not any(all(x[k] == expected[k] for k in ("vendor_id", "device_id")) for x in drivers):
            blockers.append({"modules": ["gop", "identity"],
                             "reason": "unchanged donor PCI EFI image does not match the base vendor/device"})
    return {**root, "module_order": order, "selected_donors": donor_rows, "module_donors": modules,
            "blockers": blockers, "construction_status": "BLOCKED"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("spec", type=Path, help="JSON with branch, board, base, donors and modules")
    args = parser.parse_args()
    try:
        spec = json.loads(args.spec.read_text())
        get = lambda path: read_rom(args.spec.parent / path)[1]
        result = compose(spec["branch"], spec["board"], get(spec["base"]), spec["modules"],
                         {label: get(path) for label, path in spec["donors"].items()})
        print(json.dumps(result, indent=2))
    except (KeyError, TypeError, OSError, ValueError) as exc:
        parser.exit(2, f"Composition error: {exc}\n")


if __name__ == "__main__":
    main()
