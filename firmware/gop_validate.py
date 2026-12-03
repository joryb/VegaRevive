"""Validate a PCI EFI image and compare its static constraints with a target."""

import argparse
from hashlib import sha256
from itertools import pairwise
import json
from pathlib import Path
from struct import iter_unpack

from .gop import references
from .parser import RomError
from .parser.__main__ import extraction_plan, identity, read_rom

PE_SPEC = "https://learn.microsoft.com/en-us/windows/win32/debug/pe-format"
PCI_SPEC = "https://uefi.org/specs/UEFI/2.11/14_Protocols_PCI_Bus_Support.html"


def inspect_pe(raw):
    gop = references(raw)

    def read(offset, length):
        if offset < 0 or length < 0 or offset + length > len(raw):
            raise RomError("PE field exceeds the extracted image")
        return raw[offset:offset + length]

    def uint(offset, length):
        return int.from_bytes(read(offset, length), "little")

    def aligned(value, alignment):
        return (value + alignment - 1) // alignment * alignment

    pe = uint(60, 4)
    machine, count = uint(pe + 4, 2), uint(pe + 6, 2)
    optional, size = pe + 24, uint(pe + 20, 2)
    if machine != 0x8664 or uint(optional, 2) != 0x20B or not 1 <= count <= 96 or size < 112:
        raise RomError("only bounded x64 PE32+ EFI images are supported")
    read(optional, size)
    table = optional + size
    read(table, count * 40)
    entry, section_alignment, file_alignment = (uint(optional + n, 4) for n in (16, 32, 36))
    image_size, headers, stored = (uint(optional + n, 4) for n in (56, 60, 64))
    subsystem = uint(optional + 68, 2)
    if subsystem not in (11, 12) or any(not x or x & (x - 1) for x in (section_alignment, file_alignment)):
        raise RomError("invalid EFI subsystem or PE alignment")
    if (file_alignment > section_alignment or (section_alignment < 4096 and file_alignment != section_alignment) or
            headers % file_alignment or image_size % section_alignment or
            not table + count * 40 <= headers <= len(raw)):
        raise RomError("inconsistent PE image/header alignment or extent")
    sections = []
    raw_spans = []
    virtual_spans = []
    for index in range(count):
        pos = table + index * 40
        name = read(pos, 8).rstrip(b"\0").decode("ascii", "replace")
        virtual_size, rva, length, offset = (uint(pos + n, 4) for n in (8, 12, 16, 20))
        flags = uint(pos + 36, 4)
        if rva % section_alignment or rva < aligned(headers, section_alignment):
            raise RomError("misaligned PE section RVA")
        end = aligned(rva + max(virtual_size, length), section_alignment)
        if end > image_size:
            raise RomError("PE section exceeds image size")
        virtual_spans.append((rva, end))
        if length:
            if offset % file_alignment or length % file_alignment or offset < headers:
                raise RomError("misaligned or overlapping PE section data")
            read(offset, length)
            raw_spans.append((offset, offset + length))
        sections.append({"name": name, "rva": rva, "virtual_size": virtual_size, "offset": offset,
                         "length": length, "executable": bool(flags & 0x20000000)})
    if any(a[1] > b[0] for spans in (raw_spans, virtual_spans) for a, b in pairwise(sorted(spans))):
        raise RomError("overlapping PE sections")
    if not any(s["executable"] and s["rva"] <= entry < s["rva"] + min(s["length"], s["virtual_size"])
               for s in sections):
        raise RomError("EFI entry point is outside file-backed executable sections")

    n_dirs = uint(optional + 108, 4)
    if n_dirs > (size - 112) // 8:
        raise RomError("PE directory count exceeds optional header")
    certificates = []
    if n_dirs > 4:
        security = optional + 112 + 4 * 8
        offset, length = uint(security, 4), uint(security + 4, 4)
        if offset or length:
            if not offset or length < 8 or offset % 8 or length % 8 or any(end > offset for _, end in raw_spans):
                raise RomError("invalid PE certificate table span")
            read(offset, length)
            cursor = offset
            while cursor < offset + length:
                item = uint(cursor, 4)
                step = aligned(item, 8)
                if item < 8 or cursor + step > offset + length:
                    raise RomError("invalid WIN_CERTIFICATE record length")
                certificates.append({"offset": cursor, "size": item, "revision": uint(cursor + 4, 2),
                                     "type": uint(cursor + 6, 2)})
                cursor += step

    checksum_offset = optional + 64
    total = 0
    for offset, (word,) in enumerate(iter_unpack("<H", raw + b"\0" * (len(raw) % 2))):
        if not checksum_offset <= 2 * offset < checksum_offset + 4:
            total += word
            total = (total & 0xffff) + (total >> 16)
    computed = ((total & 0xffff) + (total >> 16)) + len(raw)
    return {
        **gop, "machine": machine, "subsystem": subsystem, "entry_rva": entry,
        "sections": sections, "certificate_records": certificates,
        "certificate_trust": "NOT_VERIFIED",
        "checksum": {"stored": stored, "computed": computed,
                     "status": "ABSENT" if not stored else "PASS" if stored == computed else "FAIL"},
        "source": PE_SPEC,
    }


def validate(raw, source, index, target=None, capacity=None):
    images = source["pci_images"]
    if not 0 <= index < len(images) or images[index]["code_type"] != 3:
        raise RomError("selected source index is not an EFI PCI image")
    for candidate in (source, target):
        if candidate is None:
            continue
        for image in candidate["pci_images"]:
            pcir = image["offset"] + image["fields"]["pcir_offset"]["value"]
            if image["offset"] % 512 or image["size"] % 512 or pcir % 4:
                raise RomError("unaligned PCI ROM image or PCIR")
            if image["code_type"] == 0 and not image["checksum"]["valid"]:
                raise RomError("legacy PCI ROM checksum failed")
            if image["code_type"] == 3 and image["fields"]["initialization_blocks"]["value"] * 512 != image["size"]:
                raise RomError("EFI initialization and PCIR lengths disagree")
    # Decompress from the selected source bytes; a separately supplied PE
    # would not establish provenance.
    if sha256(raw).hexdigest() != source["sha256"]:
        raise RomError("source report hash mismatch")
    # Extract exactly this image; privilege no other EFI image in the chain.
    filtered = {**source, "pci_images": [images[index]], "psp": None}
    pe = inspect_pe(extraction_plan(raw, filtered, True)["pci-0-uefi.efi"])
    header = images[index]["fields"]
    if any(pe[key] != header[key]["value"] for key in ("subsystem", "machine")):
        raise RomError("EFI ROM header and PE machine or subsystem differ")
    if pe["checksum"]["status"] == "FAIL":
        raise RomError("PE checksum failed")
    if not pe["guid_references"]:
        raise RomError("no GOP GUID in extracted PE")
    source_id = identity(source)["pci_images"][index]
    target_id = identity(target)["pci_images"][0] if target else None
    blockers = []
    if target_id and any(target_id[key] != source_id[key] for key in ("device_id", "vendor_id")):
        blockers.append("PCIR vendor/device mismatch for unchanged donor image")
    if target is not None:
        if capacity is None:
            blockers.append("physical flash capacity not established")
        elif target["size"] > capacity:
            blockers.append("target dump exceeds supplied physical capacity")
        # A physical dump may already fill its chip. Checking the length
        # cannot establish that any region may be overwritten or moved.
        blockers.append("no proven layout or integrity coverage for transplantation")
    blockers.extend(["UEFI authorization and signature trust unverified",
                     "target display routing and runtime compatibility unverified"])
    tables = (source.get("atom") or {}).get("data_tables", [])
    paths = next((t["fields"]["path_count"]["value"] for t in tables
                  if t["name"] == "displayobjectinfo" and "path_count" in t["fields"]), None)
    return {
        "source_sha256": source["sha256"], "target_sha256": target["sha256"] if target else None,
        "source_pci": source_id, "target_pci": target_id, "source_display_path_count": paths,
        "efi_rom_offset": images[index]["offset"], "diagnostic_chip_capacity_bytes": capacity,
        "pe": pe, "structure_status": "PASS",
        "transplant_status": "BLOCKED", "blockers": blockers, "flashable": False,
        "pci_source": PCI_SPEC,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("--index", type=int, default=1)
    parser.add_argument("--target", type=Path)
    parser.add_argument("--capacity", type=int)
    args = parser.parse_args()
    try:
        raw, source = read_rom(args.source)
        target = read_rom(args.target)[1] if args.target else None
        if args.capacity is not None and args.capacity <= 0:
            raise RomError("capacity must be positive")
        print(json.dumps(validate(raw, source, args.index, target, args.capacity), indent=2))
    except (OSError, ValueError) as exc:
        parser.exit(2, f"GOP validation error: {exc}\n")


if __name__ == "__main__":
    main()
