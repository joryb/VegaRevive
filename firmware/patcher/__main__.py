"""Verify MI25 backups or dry-run a patch under an approved digest policy."""

import argparse
import json
import os
import re
import stat
import tempfile
from hashlib import sha256
from pathlib import Path

from firmware.parser import RomError, analyze_rom
from firmware.parser.__main__ import identity, read_rom
from firmware.parser.rom import MAX_ROM_BYTES

# Populate through source review only after board and protection coverage are
# validated. An empty registry is an intentional gate for Phase 1, not a bypass.
APPROVED_REVISIONS = {}


def verify_reads(paths):
    if len(paths) != 3:
        raise RomError("provide three separately created read files")
    seen = set()
    first = None
    for path in paths:
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
        with os.fdopen(fd, "rb") as handle:
            info = os.fstat(handle.fileno())
            inode = (info.st_dev, info.st_ino)
            if not stat.S_ISREG(info.st_mode) or inode in seen:
                raise RomError("provide three separately created read files")
            seen.add(inode)
            if not 0 < info.st_size <= MAX_ROM_BYTES:
                raise RomError("read file size is outside the supported ROM bounds")
            contents = handle.read(MAX_ROM_BYTES + 1)
            after = os.fstat(handle.fileno())
            if len(contents) != info.st_size or (info.st_mtime_ns, info.st_ctime_ns) != (
                    after.st_mtime_ns, after.st_ctime_ns):
                raise RomError("read file changed during verification")
        if first is None:
            first = contents
        elif contents != first:
            raise RomError("independent backup reads differ")
    report = analyze_rom(first)
    details = identity(report)
    if not details["pci_images"] or any(
        p["vendor_id"] != 0x1002 or p["device_id"] != 0x6860 for p in details["pci_images"]
    ):
        raise RomError("PCI image identity is not the admitted MI25 candidate 1002:6860")
    if not report["atom"] or not report["atom"].get("data_directory"):
        raise RomError("MI25 backup lacks a supported ATOM table directory")
    if any(not image["checksum"]["valid"] for image in report["pci_images"] if "checksum" in image):
        raise RomError("MI25 backup has an invalid legacy checksum")
    if report["psp"] and not report["psp"]["checksum"]["valid"]:
        raise RomError("MI25 backup has an invalid PSP directory checksum")
    return first, report, details


def backup(paths, board, directory, chip_model=None, chip_bytes=None):
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,79}", board) or board in {".", ".."}:
        raise RomError("board label must be a short identifier")
    raw, report, details = verify_reads(paths)
    if chip_model is not None or chip_bytes is not None:
        if not chip_model or not chip_model.strip() or chip_bytes != len(raw):
            raise RomError("exact chip model and capacity matching all physical reads required")
    manifest = {"schema_version": 1, "board_label": board, "sha256": report["sha256"],
                "bytes": len(raw), "read_files": [p.name for p in paths], "identity": details,
                "independence": "operator-attested; only distinct files and byte agreement were verified"}
    manifest["spi_chip"] = {"model": chip_model, "capacity_bytes": chip_bytes,
                            "capacity_match_status": "PASS" if chip_bytes is not None else "UNKNOWN",
                            "chip_identity_and_voltage_status": "operator verification required"}
    directory.mkdir()
    # Stage within the newly created directory. A manifest is the commit marker.
    with tempfile.NamedTemporaryFile(dir=directory, delete=False) as file:
        path = Path(file.name)
        file.write(raw)
        file.flush()
        os.fsync(file.fileno())
    path.chmod(0o444)
    path.rename(directory / "original.rom")
    with (directory / "manifest.json").open("x") as file:
        json.dump(manifest, file, indent=2)
        file.write("\n")
    (directory / "manifest.json").chmod(0o444)
    directory.chmod(0o555)
    return manifest


def dry_run(raw, report, changes, policy):
    """Validate reversible changes and a known legacy checksum byte in memory."""
    if sha256(raw).hexdigest() != report["sha256"]:
        raise RomError("input bytes do not match the parsed report digest")
    if policy is None:
        raise RomError(f"unsupported or unapproved firmware SHA-256 {report['sha256']}")
    allowed = policy["allowed_ranges"]
    protected = []
    if psp := report.get("psp"):
        directory = psp["directory"]
        protected.append((directory["offset"], directory["offset"] + directory["size"]))
        for entry in psp["payloads"]:
            if not (region := entry.get("payload")):
                continue
            fields = region["fields"]
            if any(fields.get(flag, {}).get("value") for flag in ("signed_flag_raw", "encrypted_flag_raw")):
                protected.append((region["offset"], region["offset"] + region["size"]))
    checksum = policy["checksum_offset"]
    image = report["pci_images"][0].get("checksum")
    if not image or not image["valid"] or not 0 <= checksum < image["size"]:
        raise RomError("approved checksum policy does not match the verified legacy image")
    if any(start <= checksum < end for start, end in protected):
        raise RomError("approved checksum byte overlaps known protected firmware")
    candidate = bytearray(raw)
    changed_bytes = []
    seen = {checksum}
    if not isinstance(changes, list) or not changes:
        raise RomError("patch changes must be a nonempty list")
    for item in changes:
        if not isinstance(item, dict):
            raise RomError("patch entry must be an object")
        offset = item.get("offset")
        before, after = item.get("before"), item.get("after")
        if type(offset) is not int or any(type(x) is not int or not 0 <= x <= 255 for x in (before, after)):
            raise RomError("invalid patch entry. Use integer offset/before/after fields.")
        if offset in seen or not 0 <= offset < len(raw) or not any(begin <= offset < end for begin, end in allowed):
            raise RomError(f"duplicate or disallowed offset {offset:#x}")
        if any(start <= offset < end for start, end in protected):
            raise RomError(f"known protected firmware overlap at {offset:#x}")
        if raw[offset] != before or before == after:
            raise RomError(f"preimage or no-op mismatch at {offset:#x}")
        seen.add(offset)
        candidate[offset] = after
        changed_bytes.append({"offset": offset, "before": before, "after": after, "kind": "reviewed_change"})
    old_checksum = candidate[checksum]
    new_checksum = (old_checksum - sum(candidate[:image["size"]])) % 256
    if old_checksum != new_checksum:
        candidate[checksum] = new_checksum
        changed_bytes.append({"offset": checksum, "before": old_checksum, "after": new_checksum,
                              "kind": "legacy_sum8_update"})
    checked = analyze_rom(candidate)
    if identity(checked) != identity(report) or not checked["pci_images"][0]["checksum"]["valid"]:
        raise RomError("post-image validation failed")
    if checked["psp"] and not checked["psp"]["checksum"]["valid"]:
        raise RomError("post-image PSP directory checksum check failed")
    return {"schema_version": 1, "mode": "dry_run", "original_sha256": report["sha256"],
            "candidate_sha256": checked["sha256"], "changes": changed_bytes,
            "reverse": [{"offset": c["offset"], "before": c["after"], "after": c["before"]}
                        for c in reversed(changed_bytes)]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    verify = sub.add_parser("backup")
    verify.add_argument("--board", required=True)
    verify.add_argument("--attest-physical-reads", action="store_true", required=True,
                        help="confirm you independently read the original full flash from this board three times")
    verify.add_argument("--directory", type=Path, required=True)
    verify.add_argument("--chip-model")
    verify.add_argument("--chip-bytes", type=int)
    verify.add_argument("reads", nargs=3, type=Path)
    plan = sub.add_parser("dry-run")
    plan.add_argument("backup_directory", type=Path)
    plan.add_argument("changes_json", type=Path)
    args = parser.parse_args()
    try:
        if args.command == "backup":
            result = backup(args.reads, args.board, args.directory, args.chip_model, args.chip_bytes)
        else:
            raw, report = read_rom(args.backup_directory / "original.rom")
            metadata = json.loads((args.backup_directory / "manifest.json").read_text())
            if metadata.get("sha256") != report["sha256"] or metadata.get("identity") != identity(report):
                raise RomError("board backup digest or identity mismatch")
            result = dry_run(raw, report, json.loads(args.changes_json.read_text()),
                             APPROVED_REVISIONS.get(report["sha256"]))
        print(json.dumps(result, indent=2))
    except (OSError, ValueError) as exc:
        parser.exit(2, f"Firmware error: {exc}\n")


if __name__ == "__main__":
    main()
