"""Compare archived ATOM v4.1 voltage objects without accessing hardware."""

import argparse
import hashlib
import json
import struct
from difflib import SequenceMatcher
from pathlib import Path

from firmware.parser.__main__ import catalog, read_rom


def decode(path, expected):
    raw, report = read_rom(path)
    if report["sha256"] != expected["sha256"]:
        raise ValueError("Image does not match the reviewed digest")
    entry = catalog(report)["atom.data.20.voltageobject_info"]
    start = entry["offset"]
    data = raw[start : start + entry["size"]]
    if struct.unpack_from("<HBB", data) != (len(data), 4, 1):
        raise ValueError("Expected VoltageObjectInfo 4.1")
    objects = {}
    core = b""
    pos = 4
    while pos < len(data):
        rail, mode, size = struct.unpack_from("<BBH", data, pos)
        key = f"type{rail}_mode{mode}"
        if size < 4 or pos + size > len(data) or key in objects:
            raise ValueError("Invalid or duplicate voltage object")
        obj = data[pos : pos + size]
        objects[key] = hashlib.sha256(obj).hexdigest()
        if (rail, mode) == (1, 3):
            core = obj
        pos += size
    if len(core) < 14 or core[8] & 1 or core[-2:] != b"\xff\x00":
        raise ValueError("Unexpected VDDC record encoding")
    writes = [
        f"0x{reg:02x}=0x{value:02x}"
        for reg, value in struct.iter_unpack("<HH", core[12:-2])
    ]
    return {
        "object_sha256": objects,
        "VDDC_bytes": len(core),
        "regulator_id": hex(core[4]),
        "i2c_id": hex(core[5]),
        "slave_address_raw": hex(core[6]),
    }, writes


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    labels = ["brown", "green", "WX-AMD", "WX-HP"]
    parser.add_argument("images", type=Path, nargs=4, help=" / ".join(labels))
    args = parser.parse_args()
    expected = json.loads(Path(__file__).with_name("summary.json").read_text())
    records, writes = {}, {}
    for label, path in zip(labels, args.images):
        records[label], writes[label] = decode(path, expected[label])
    base = writes["brown"]
    for label in labels[1:]:
        other = writes[label]
        matcher = SequenceMatcher(None, base, other, autojunk=False)
        records[label]["changes_from_brown"] = [
            {"brown_index": i, "brown": base[i:j], "candidate": other[k:l]}
            for tag, i, j, k, l in matcher.get_opcodes()
            if tag != "equal"
        ]
    print(json.dumps(records, indent=2))


if __name__ == "__main__":
    main()
