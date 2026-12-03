"""Validate logical display connector and encoder references in a parsed Vega ROM."""

import argparse
import json
from pathlib import Path

from .parser import RomError
from .parser.__main__ import read_rom


def inspect(report):
    atom = report.get("atom") or {}
    region = next((item for item in atom.get("data_tables", ()) if item["name"] == "displayobjectinfo"), None)
    if not region or region["revision"] != [1, 4]:
        raise RomError("supported ATOM DisplayObjectInfo revision 1.4 is required")
    fields = {key: field["value"] for key, field in region["fields"].items()}
    rows = [row for row in region["children"] if row["name"].startswith("path[")]
    chains = {row["offset"] - region["offset"]: row for row in region["children"]
              if row["name"].startswith("record_chain[")}
    if len(rows) != fields["path_count"]:
        raise RomError("display path inventory and table count disagree")
    mask = fields["supported_devices"]
    output, seen_connectors, used_mask = [], set(), 0
    for row in rows:
        values = {key: field["value"] for key, field in row["fields"].items()}
        object_id = values["display_object_id"]
        true_connector = object_id >> 12 == 3
        tag = values["device_tag"]
        pointers = {}
        for point in ("display_record_offset", "encoder_record_offset", "external_encoder_record_offset"):
            relative = values[point]
            if relative and relative not in chains:
                raise RomError(f"display path {row['name']} points outside decoded record chains")
            if relative:
                chain = chains[relative]
                pointers[point] = {"offset": chain["offset"], "bytes": chain["size"],
                                   "records": [{"name": child["name"], "offset": child["offset"],
                                                "fields": child["fields"]} for child in chain["children"]]}
        if true_connector:
            if object_id in seen_connectors or tag == 0 or tag & ~mask:
                raise RomError("duplicate connector, empty device tag or unavailable device tag")
            if not values["encoder_object_id"] or "display_record_offset" not in pointers:
                raise RomError("connector lacks a logical encoder or record chain")
            seen_connectors.add(object_id)
            used_mask |= tag
        output.append({"table_entry": row["name"], "offset": row["offset"], "object_ids": {
            key: values[key] for key in ("display_object_id", "encoder_object_id", "external_encoder_object_id")},
            "logical_connector": true_connector, "device_tag": tag, "record_chains": pointers,
            "physical_port": "UNKNOWN"})
    return {"sha256": report["sha256"], "table_offset": region["offset"], "revision": region["revision"],
            "device_mask": mask, "connector_covered_mask": used_mask,
            "other_mask_bits": mask & ~used_mask, "paths": output,
            "status": "STRUCTURAL_PASS", "physical_routing": "NOT_RUN",
            "ordinary_wx_gop_mask_gate": "REJECTS_ZERO_MASK" if not mask else "NONZERO_MASK_PASSES_THIS_CHECK",
            "source": "firmware/analysis/phase3/rea-gop-followup.json"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("roms", nargs="+", type=Path)
    args = parser.parse_args()
    try:
        print(json.dumps([inspect(read_rom(path)[1]) for path in args.roms], indent=2))
    except (KeyError, ValueError, OSError) as exc:
        parser.exit(2, f"Display graph: {exc}\n")


if __name__ == "__main__":
    main()
