"""Identify GOP GUID references in a previously extracted PE/COFF executable."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
from uuid import UUID

GOP = UUID("9042a9de-23dc-4a38-96fb-7aded080516a")
SOURCE = "https://uefi.org/specs/UEFI/2.11/12_Protocols_Console_Support.html#efi-graphics-output-protocol"


def references(raw):
    pe = int.from_bytes(raw[60:64], "little")
    if len(raw) < 64 or raw[:2] != b"MZ" or pe < 64 or raw[pe:pe+4] != b"PE\0\0":
        raise ValueError("expected an extracted PE/COFF executable")
    offset = raw.find(GOP.bytes_le)
    hits = []
    while offset >= 0:
        hits.append({"offset": offset, "size": 16, "data_type": "GUID_LE", "value": str(GOP),
                     "original_value": str(GOP), "proposed_value": None, "unit": None,
                     "structure_owner": "extracted PE/COFF", "source_reference": SOURCE,
                     "confidence": "high", "validation_status": "VERIFIED",
                     "dependencies": ["firmware loads this PCI image", "GOP installed by driver"],
                     "potential_consequences": []})
        offset = raw.find(GOP.bytes_le, offset + 16)
    return {"sha256": sha256(raw).hexdigest(), "offset_domain": "extracted_efi_file",
            "guid_references": hits, "display_execution_status": "NOT_RUN"}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", type=Path)
    args = parser.parse_args()
    try:
        with args.path.open("rb") as handle:
            raw = handle.read(16 * 1024 * 1024 + 1)
        if len(raw) > 16 * 1024 * 1024:
            raise ValueError("executable exceeds the 16 MiB inspection limit")
        print(json.dumps(references(raw), indent=2))
    except (ValueError, OSError) as exc:
        parser.exit(2, f"GOP error: {exc}\n")
