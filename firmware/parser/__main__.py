"""Analyze, extract or compare local VGA ROMs."""

import argparse
import json
from hashlib import sha256
from pathlib import Path

from .rom import MAX_ROM_BYTES, RomError, analyze_rom


def read_rom(path):
    with path.open("rb") as handle:
        raw = handle.read(MAX_ROM_BYTES + 1)
    return raw, analyze_rom(raw)


def identity(report):
    images = []
    for image in report["pci_images"]:
        pcir = image["children"][0]["fields"]
        images.append({key: pcir[key]["value"] for key in ("vendor_id", "device_id", "code_type")})
    atom = report["atom"]
    subsystem = {}
    if atom:
        fields = atom["header"]["fields"]
        subsystem = {key: fields[key]["value"] for key in ("subsystem_vendor_id", "subsystem_device_id")
                     if key in fields}
    return {"pci_images": images, **subsystem}


def field_differences(left, right):
    changes = []
    for name in sorted(left.keys() | right.keys()):
        before, after = left.get(name), right.get(name)
        if before and after and before["value"] == after["value"] and before["data_type"] == after["data_type"]:
            continue
        changes.append({"field": name, "left": before, "right": after})
    return changes


def compare_regions(left, right):
    before = {r["name"]: r for r in left["children"]}
    after = {r["name"]: r for r in right["children"]}
    return {"fields": field_differences(left["fields"], right["fields"]),
            "children": [region_diff(name, before.get(name), after.get(name))
                         for name in sorted(before.keys() | after.keys())]}


def region_diff(label, left, right):
    def compact(region):
        return {k: region[k] for k in ("offset", "size", "sha256")} if region else None

    before, after = compact(left), compact(right)
    if left is None:
        status = "right_only"
    elif right is None:
        status = "left_only"
    elif before["sha256"] == after["sha256"]:
        status = "identical" if left["offset"] == right["offset"] else "identical_relocated"
    else:
        status = "modified"
    result = {"name": label, "left": before, "right": after, "status": status}
    if status == "modified":
        result["changes"] = compare_regions(left, right)
    return result


def byte_runs(left, right):
    """Run-length comparison at identical file offsets, independent of section moves."""
    runs = []
    previous = None
    for offset, pair in enumerate(zip(left, right)):
        state = "identical" if pair[0] == pair[1] else "modified"
        if state != previous:
            runs.append({"offset": offset, "size": 0, "status": state})
            previous = state
        runs[-1]["size"] += 1
    if len(left) != len(right):
        runs.append({"offset": min(len(left), len(right)), "size": abs(len(left)-len(right)),
                     "status": "left_only" if len(left) > len(right) else "right_only"})
    return runs


def catalog(report):
    regions = {img["name"]: img for img in report["pci_images"]}
    if atom := report["atom"]:
        regions["atom.header"] = atom["header"]
        for kind in ("command", "data"):
            for table in atom.get(kind + "_tables", []):
                regions[f"atom.{kind}.{table['index']:02x}.{table['name']}"] = table
    if psp := report["psp"]:
        regions["psp.directory"] = psp["directory"]
        indices = {}
        for entry in psp["payloads"]:
            typ = entry["entry_type"]
            n = indices.get(typ, 0)
            indices[typ] = n + 1
            if "payload" in entry:
                regions[f"psp.type_{typ:02x}[{n}]"] = entry["payload"]
    return regions


def comparison(left_raw, left, right_raw, right):
    before, after = catalog(left), catalog(right)
    sections = [region_diff(name, before.get(name), after.get(name))
                for name in sorted(before.keys() | after.keys())]
    for section in sections:
        if section["status"] != "modified":
            continue
        a, b = section["left"], section["right"]
        old = left_raw[a["offset"]:a["offset"] + a["size"]]
        new = right_raw[b["offset"]:b["offset"] + b["size"]]
        ranges = [run for run in byte_runs(old, new) if run["status"] != "identical"]
        for run in ranges:
            if run["size"] <= 32:
                start, end = run["offset"], run["offset"] + run["size"]
                run.update(left_hex=old[start:end].hex(), right_hex=new[start:end].hex())
        section["changed_relative_ranges"] = ranges
    return {
        "schema_version": 1, "left_sha256": left["sha256"], "right_sha256": right["sha256"],
        "left_identity": identity(left), "right_identity": identity(right),
        "by_file_offset": byte_runs(left_raw, right_raw),
        "sections": sections,
    }


def extraction_plan(raw, report, unpack_efi):
    plan = {}
    for index, image in enumerate(report["pci_images"]):
        offset, size = image["offset"], image["size"]
        plan[f"pci-{index}.rom"] = raw[offset:offset+size]
        if detail := image.get("efi_payload"):
            start = detail["offset"]
            candidate = raw[start:start+detail["size"]]
            compression = detail["compression_type"]
            plan[f"pci-{index}-uefi.payload"] = candidate
            if unpack_efi:
                if compression == 1:
                    try:
                        from uefi_firmware import efi_compressor
                    except ImportError as exc:
                        raise RomError("Install optional uefi-firmware==1.17 in an isolated Python environment") from exc
                    try:
                        executable = efi_compressor.EfiDecompress(candidate, len(candidate))
                    except Exception as exc:
                        raise RomError(f"UEFI decompression failed: {exc}") from exc
                    if len(executable) != int.from_bytes(candidate[4:8], "little"):
                        raise RomError("decompressed EFI image has unexpected length")
                elif compression == 0:
                    executable = candidate
                else:
                    raise RomError(f"EFI compression {compression} is unsupported")
                pe = int.from_bytes(executable[60:64], "little")
                if len(executable) < 64 or executable[:2] != b"MZ" or pe < 64 or executable[pe:pe+4] != b"PE\0\0":
                    raise RomError("EFI payload lacks a valid DOS/PE signature pair")
                plan[f"pci-{index}-uefi.efi"] = executable
    if report["psp"]:
        for entry in report["psp"]["payloads"]:
            if payload := entry.get("payload"):
                offset, size = payload["offset"], payload["size"]
                name = f"psp-{entry['index']:02d}-type-{entry['entry_type']:02x}.bin"
                plan[name] = raw[offset:offset+size]
    return plan


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    for name in ("inspect", "compare", "extract"):
        command = sub.add_parser(name)
        command.add_argument("rom", type=Path)
        if name == "compare":
            command.add_argument("other", type=Path)
        if name == "extract":
            command.add_argument("directory", type=Path)
            command.add_argument("--decompress-efi", action="store_true")
        else:
            command.add_argument("-o", "--output", type=Path)
    args = parser.parse_args()
    try:
        raw, report = read_rom(args.rom)
        if args.command == "inspect":
            result = report
        elif args.command == "compare":
            other_raw, other = read_rom(args.other)
            result = comparison(raw, report, other_raw, other)
        else:
            plan = extraction_plan(raw, report, args.decompress_efi)
            args.directory.mkdir()
            result = {"source_rom_sha256": report["sha256"], "outputs": {}}
            for name, payload in plan.items():
                (args.directory / name).write_bytes(payload)
                result["outputs"][name] = {"size": len(payload), "sha256": sha256(payload).hexdigest()}
            (args.directory / "manifest.json").write_text(json.dumps(result, indent=2) + "\n")
        output = json.dumps(result, indent=2) + "\n"
        if getattr(args, "output", None):
            with args.output.open("x") as handle:
                handle.write(output)
        else:
            print(output, end="")
    except (RomError, OSError) as exc:
        parser.exit(2, f"ROM error: {exc}\n")


if __name__ == "__main__":
    main()
