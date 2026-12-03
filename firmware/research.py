"""Evidence-bound firmware dependencies and reversible research profiles."""

import argparse
from hashlib import sha256
import json
from pathlib import Path

from .branches.__main__ import CATALOG
from .parser import RomError, analyze_rom
from .parser.__main__ import read_rom, identity
from .powerplay_edit import plan_edit

PROFILES = {
    "STOCK": ("Factory baseline", ()),
    "COMPUTE-ECO": ("Sustained efficiency", ("powerplay", "thermal")),
    "COMPUTE-BALANCED": ("Sustained balance", ("powerplay", "core_clock", "thermal")),
    "COMPUTE-PERFORMANCE": ("Throughput in reviewed limits", ("powerplay", "core_clock", "hbm_clock", "voltage")),
    "COMPUTE-HEADLESS": ("Retain initialization with inactive displays", ("gop", "pcie")),
    "COMPUTE-MULTI-GPU": ("Enumeration and sustained concurrent compute", ("multi_gpu", "thermal")),
    "UNIVERSAL-NATIVE": ("Signed native identity driver compatibility", ("identity", "powerplay")),
    "UNIVERSAL-COMPUTE": ("Headless Windows and Linux compute", ("identity", "powerplay", "pcie")),
    "UNIVERSAL-DISPLAY": ("Graphics plus compute on the physical connector", ("identity", "gop", "minidp")),
    "UNIVERSAL-MULTI": ("Cross-platform independent secondary accelerators", ("identity", "multi_gpu")),
}
STATES = {"VERIFIED", "INFERRED", "UNKNOWN", "HARDWARE_VALIDATION_REQUIRED"}


def graph(report, selected, donor_reports=None):
    catalog = json.loads(CATALOG.read_text())["modules"]
    if not isinstance(selected, (tuple, list)) or set(selected) - catalog.keys():
        raise RomError("known firmware modules required")
    tables = (report.get("atom") or {}).get("data_tables", [])
    known = {}
    def include(name, chain):
        if name in chain:
            raise RomError("cyclic firmware dependency")
        if name in known:
            return
        dependencies = list(catalog.get(name, []))
        known[name] = {"id": name, "kind": "module" if name in catalog else "dependency",
                       "classification": "HARDWARE_VALIDATION_REQUIRED" if name in catalog else "UNKNOWN",
                       "evidence": ["firmware/branches/catalog.json"], "depends": dependencies}
        for dependency in dependencies:
            include(dependency, chain | {name})
    for name in sorted(set(selected)):
        include(name, set())
    revision_blockers = []
    # Complete substitution requires the same named table and revision.
    base = {t["name"]: t for t in tables}
    for alias, donor in sorted((donor_reports or {}).items()):
        if not isinstance(donor.get("sha256"), str):
            raise RomError("donor report lacks a source identity")
        for row in (donor.get("atom") or {}).get("data_tables", []):
            same = base.get(row["name"])
            if same and same["revision"] != row["revision"]:
                revision_blockers.append({"donor": alias, "table": row["name"], "status": "BLOCKED",
                                          "reason": "table revisions differ", "source": same["revision"],
                                          "replacement": row["revision"]})
        if donor["sha256"] != report["sha256"]:
            revision_blockers.append({"donor": alias, "status": "BLOCKED",
                                      "reason": "board, electrical, initialization and integrity dependencies unverified"})
    edges = sorted(({"from": n["id"], "to": dep, "evidence": n["evidence"]} for n in known.values()
                    for dep in n["depends"]), key=lambda e: (e["from"], e["to"]))
    # Detect malformed catalogs and cycles before emitting any decision.
    def visit(name, chain):
        if name in chain:
            raise RomError("cyclic firmware dependency")
        for dep in known[name]["depends"]:
            visit(dep, chain | {name})
    for name in known:
        visit(name, set())
    fields = []
    def flatten(region):
        for name, field in region["fields"].items():
            fields.append({"structure": region["name"], "name": name, "offset": field["offset"],
                           "length": field["size"], "value": field["value"],
                           "data_type": field["data_type"], "units": field.get("unit"),
                           "classification": ("UNKNOWN" if field.get("confidence") == "unknown"
                                              else "VERIFIED" if field.get("confidence") == "high"
                                              else "INFERRED" if field["source_reference"] else "UNKNOWN"),
                           "evidence": field["source_reference"]})
        for child in region["children"]:
            flatten(child)
        for span in region.get("unknown_ranges", []):
            fields.append({"structure": region["name"], "name": "uninterpreted",
                           "offset": span["offset"], "length": span.get("size", span.get("length")),
                           "data_type": "unknown_bytes", "units": None, "value": None,
                           "classification": "UNKNOWN", "evidence": span.get("source_reference")})
    atom = report.get("atom") or {}
    for table in tables + atom.get("command_tables", []):
        flatten(table)
    for key in ("header", "data_directory", "command_directory"):
        if atom.get(key):
            flatten(atom[key])
    unresolved = sorted(n["id"] for n in known.values() if n["classification"] != "VERIFIED")
    return {"schema": 1, "rom_sha256": report["sha256"], "nodes": list(known.values()), "edges": edges,
            "fields": fields, "unresolved": unresolved, "incompatibilities": revision_blockers,
            "hardware_qualification": "BLOCKED", "flashable": False}


def sealed(document):
    return sha256(json.dumps(document, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()).hexdigest()


def profile(raw, name, board, request=None):
    if name not in PROFILES or not isinstance(board, str) or not board.strip():
        raise RomError("known profile and physical board label required")
    if name == "STOCK" and request is not None:
        raise RomError("Stock retains the original bytes")
    purpose, modules = PROFILES[name]
    report = analyze_rom(raw)
    if name.startswith("UNIVERSAL-") and any(
            (image["vendor_id"], image["device_id"]) != (0x1002, 0x6860)
            for image in identity(report)["pci_images"]):
        raise RomError("Universal research profiles require native MI25 PCI identity")
    preview = plan_edit(raw, request) if request is not None else None
    # Purely offline mutations use the existing restricted field allowlist.
    pending = bytearray(raw)
    if preview:
        for change in preview["changes"]:
            pending[change["offset"]] = change["after"]
    reverse = preview["reverse"] if preview else []
    rollback = pending.copy()
    for change in reverse:
        if rollback[change["offset"]] != change["before"]:
            raise RomError("reverse preimage mismatch")
        rollback[change["offset"]] = change["after"]
    if rollback != raw:
        raise RomError("research profile did not restore original bytes")
    result = {"schema": 1, "status": "EXPERIMENTAL", "scope": "static_analysis",
              "profile": name, "purpose": purpose,
              "source_sha256": sha256(raw).hexdigest(), "preview_sha256": sha256(pending).hexdigest(),
              "board_restriction": board, "source_provenance": "caller supplied, physical independence unverified",
              "proposed_modifications": preview, "dependencies": graph(report, list(modules)),
              "expected_effect": purpose, "known_risks": [
                  "Encoding validation provides no operating range or physical compatibility proof.",
                  "Integrity compensation and signature coverage require independent review."],
              "required_tests": ["physical board identification", "three independent SPI reads", "external recovery",
                                 "stock compute and cooling", "independent runtime behavior", "Windows and Linux regression"],
              "research_power_targets_W": [150, 175, 200, 250, 300],
              "power_targets_validation": "NOT_RUN", "qualification_status": "BLOCKED", "flashable": False,
              "round_trip": "PASS", "reverse_instruction": "verify preview SHA and replay the listed reverse bytes in memory"}
    result["manifest_sha256"] = sealed(result)
    return result


def verify_profile(raw, manifest):
    if not isinstance(manifest, dict) or "manifest_sha256" not in manifest:
        raise RomError("missing research manifest digest")
    plain = {k: v for k, v in manifest.items() if k != "manifest_sha256"}
    if sealed(plain) != manifest["manifest_sha256"]:
        raise RomError("research manifest digest mismatch")
    preview = manifest.get("proposed_modifications")
    request = None if preview is None else {
        "source_sha256": manifest["source_sha256"], "atom_revision": preview["atom_revision"],
        "edits": [{"path": f["path"], "expected_raw": f["raw_value"], "value": f["proposed_value"]}
                  for f in preview["fields"]]}
    reproduced = profile(raw, manifest["profile"], manifest["board_restriction"], request)
    if reproduced != manifest:
        raise RomError("research manifest differs from deterministic reconstruction")
    return {"status": "PASS", "scope": "static reproducible preview", "qualification": "BLOCKED"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    g = sub.add_parser("graph")
    g.add_argument("rom", type=Path)
    g.add_argument("--module", action="append", default=[])
    g.add_argument("--donor", type=Path, action="append", default=[])
    g.add_argument("--format", choices=("json", "markdown"), default="json")
    p = sub.add_parser("profile")
    p.add_argument("rom", type=Path)
    p.add_argument("name", choices=PROFILES)
    p.add_argument("--board", required=True)
    p.add_argument("--request", type=Path)
    batch = sub.add_parser("profiles", help="summarize all unchanged research profiles deterministically")
    batch.add_argument("rom", type=Path)
    batch.add_argument("--board", required=True)
    v = sub.add_parser("verify")
    v.add_argument("rom", type=Path)
    v.add_argument("manifest", type=Path)
    args = parser.parse_args()
    try:
        raw, report = read_rom(args.rom)
        if args.action == "graph":
            result = graph(report, args.module, {p.name: read_rom(p)[1] for p in args.donor})
        elif args.action == "profile":
            result = profile(raw, args.name, args.board, json.loads(args.request.read_text()) if args.request else None)
        elif args.action == "profiles":
            keys = ("profile", "source_sha256", "preview_sha256", "board_restriction", "qualification_status",
                    "round_trip", "manifest_sha256")
            result = [{key: row[key] for key in keys} for row in
                      (profile(raw, name, args.board) for name in PROFILES)]
        else:
            result = verify_profile(raw, json.loads(args.manifest.read_text()))
        if args.action == "graph" and args.format == "markdown":
            lines = ["# Firmware dependencies", "", f"Source SHA-256 `{result['rom_sha256']}`", "",
                     "| Module or dependency | Classification | Required dependencies |",
                     "| --- | --- | --- |"]
            lines.extend(f"| {n['id']} | {n['classification']} | {', '.join(n['depends'])} |" for n in result["nodes"])
            lines.extend(["", "Hardware qualification is BLOCKED.", "",
                          f"{len(result['fields'])} field observations are retained in the JSON graph."])
            print("\n".join(lines))
        else:
            print(json.dumps(result, indent=2, sort_keys=True))
    except (ValueError, KeyError, TypeError, OSError) as exc:
        parser.exit(2, f"Firmware research: {exc}\n")


if __name__ == "__main__":
    main()
