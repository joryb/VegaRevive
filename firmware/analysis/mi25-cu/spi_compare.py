"""Compare the six archived MI25 reads without modifying images or accessing devices."""
import argparse
import json
from hashlib import sha256
from pathlib import Path

from firmware.parser.__main__ import read_rom

EXPECTED = {
    "brown": "fb255131838405d2e0d44eef0f6752180f86d376e5fb6a75901c07f973449adb",
    "green": "10f3bd093dfc82e1b29f5aec0764122e806df2d0758677cb6f42162c9e29785c",
}


def inspect(folder, color, vbios):
    images = [folder / f"{color}{n}.rom" for n in range(1, 4)]
    raw, report = read_rom(images[0])
    if len(raw) != 2**20 or sha256(raw).hexdigest() != EXPECTED[color]:
        raise ValueError(f"Unexpected {color} image")
    if any(path.read_bytes() != raw for path in images[1:]):
        raise ValueError(f"Inconsistent {color} reads")
    if sha256(raw[:vbios["size"]]).hexdigest() != vbios["sha256"]:
        raise ValueError("PCI image mismatch")
    psp = report["psp"]
    entries = {}
    coverage = bytearray(len(raw))
    for row in psp["payloads"]:
        key = f"0x{row['entry_type']:02x}"
        if key in entries or "payload" not in row:
            raise ValueError("Duplicate type or unbounded payload")
        p = row["payload"]
        start, size = p["offset"], p["size"]
        body = raw[start:start + size]
        entries[key] = {"offset": hex(start), "bytes": size, "sha256": sha256(body).hexdigest(),
                        "all_zero": not any(body)}
        coverage[start:start + size] = bytes([1]) * size
    uncovered = bytes(v for v, used in zip(raw, coverage) if not used)
    return raw, {
        "sha256": report["sha256"], "directory": hex(psp["directory"]["offset"]),
        "directory_checksum_valid": psp["checksum"]["valid"],
        "outside_entries": {"bytes": len(uncovered), "zeros": uncovered.count(0),
                            "ff": uncovered.count(255),
                            "other": len(uncovered) - uncovered.count(0) - uncovered.count(255)},
        "entries": entries,
    }


def main():
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument("folder", type=Path)
    folder = args.parse_args().folder
    baseline = json.loads(Path(__file__).with_name("summary.json").read_text())
    result = {}
    a, result["brown"] = inspect(folder, "brown", baseline["brown"])
    b, result["green"] = inspect(folder, "green", baseline["green"])
    left, right = (result[c]["entries"] for c in ("brown", "green"))
    classes = {}
    for key in sorted(left.keys() | right.keys()):
        if key not in right:
            status = "brown_only"
        elif key not in left:
            status = "green_only"
        elif left[key]["sha256"] == right[key]["sha256"]:
            status = "equal"
        else:
            status = "different"
        classes.setdefault(status, []).append(key)
    result["by_type"] = classes
    step = 65536
    result["differences_per_64KiB"] = {
        hex(i): sum(x != y for x, y in zip(a[i:i+step], b[i:i+step]))
        for i in range(0, len(a), step)
    }
    result["different_bytes"] = sum(result["differences_per_64KiB"].values())
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
