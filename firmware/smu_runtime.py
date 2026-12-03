"""Offline correlation of Vega10 Linux SMC blobs, ROMs and mailbox definitions."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import struct
import zlib

from .parser import RomError
from .parser.__main__ import read_rom
from .parser.layouts import LINUX

SOURCE = LINUX + "amdgpu/amdgpu_ucode.h"
DRIVER = LINUX + "pm/powerplay/smumgr/smu9_smumgr.c"
COMMANDS = LINUX + "pm/powerplay/inc/vega10_ppsmc.h"
CGS = LINUX + "amdgpu/amdgpu_cgs.c#L397-L405"
HEADER = [
    ("size_bytes", 0, 4), ("header_size_bytes", 4, 4),
    ("header_version_major", 8, 2), ("header_version_minor", 10, 2),
    ("ip_version_major", 12, 2), ("ip_version_minor", 14, 2),
    ("ucode_version", 16, 4), ("ucode_size_bytes", 20, 4),
    ("ucode_array_offset_bytes", 24, 4), ("crc32_raw", 28, 4),
    ("ucode_start_addr", 32, 4),
]
MAILBOXES = {
    "ordinary": {"message": "C2PMSG_66", "parameter_or_readback": "C2PMSG_82", "response": "C2PMSG_90"},
    "pp_one_vf": {"message": "C2PMSG_101", "parameter_or_readback": "C2PMSG_102", "response": "C2PMSG_103"},
}
NAMES = {"GetDriverIfVersion", "SetPptLimit", "SetDriverDramAddrHigh", "SetDriverDramAddrLow",
         "TransferTableSmu2Dram", "TransferTableDram2Smu", "SetSoftMinGfxclkByIndex", "SetSoftMaxGfxclkByIndex",
         "SetSoftMinUclkByIndex", "SetSoftMaxUclkByIndex", "SetSoftMinSocclkByIndex", "SetSoftMaxSocclkByIndex",
         "GetAverageGfxclkActualFrequency"}


def decode(raw):
    if not 36 <= len(raw) <= 1024**2:
        raise RomError("unsupported SMC image extent")
    values = {name: int.from_bytes(raw[at:at+width], "little") for name, at, width in HEADER}
    start, length = values["ucode_array_offset_bytes"], values["ucode_size_bytes"]
    if ((values["header_version_major"], values["header_version_minor"]) != (1, 0)
            or (values["ip_version_major"], values["ip_version_minor"]) != (9, 0)
            or values["header_size_bytes"] != 36 or start < 36 or not length
            or start + length != values["size_bytes"] or start + length != len(raw)):
        raise RomError("invalid Vega10 SMC v1 header or payload bounds")
    body = raw[start:start+length]
    crc = zlib.crc32(body)
    return {"sha256": sha256(raw).hexdigest(), "payload_sha256": sha256(body).hexdigest(),
            "fields": {name: {"value": values[name], "offset": at, "length": width, "encoding": "uint_le",
                              "source": SOURCE, "confidence": "VERIFIED_LAYOUT"}
                       for name, at, width in HEADER},
            "crc32": {"computed_ieee_payload": crc, "stored": values["crc32_raw"],
                      "status": "MATCH" if crc == values["crc32_raw"] else "UNCONFIRMED_CHECKSUM_COVERAGE"}}, body


def correlate(body, rom, report):
    """Exact aligned nonpadding blocks. Preserve ambiguous hits outside the strongest alignment."""
    results = []
    for row in (report.get("psp") or {}).get("payloads", ()):
        region = row.get("payload")
        if not region or region["size"] < len(body):
            continue
        base = region["offset"]
        target = rom[base:base+region["size"]]
        spans = []
        for start in range(0, len(body) - 255, 256):
            piece = body[start:start+256]
            if len(set(piece)) >= 16 and target[start:start+256] == piece:
                spans.append({"payload_offset": start, "rom_offset": base + start, "bytes": 256,
                              "sha256": sha256(piece).hexdigest()})
        if spans:
            results.append({"entry_type_raw": row["entry_type"], "entry_rom_offset": base,
                            "entry_sha256": region["sha256"], "entry_bytes": region["size"],
                            "status": "ALIGNED_CONTENT_CORRELATED", "aligned_nonpadding_blocks": spans,
                            "exact_blob_identity": target == body})
    return results


def analyze(blobs, roms, definitions):
    codes = dict(re.findall(r"^#define\s+PPSMC_MSG_(\w+)\s+(0x[0-9A-Fa-f]+)", definitions, re.M))
    if not NAMES <= codes.keys():
        raise RomError("incomplete pinned Vega10 message definitions")
    bodies = []
    for name, payload in blobs:
        fields, body = decode(payload)
        bodies.append({"file": name, **fields, "reference_comparisons": [
            {"rom_sha256": report["sha256"], "correlations": correlate(body, raw, report)} for raw, report in roms]})
    return {"schema": 1, "scope": "offline read-only", "firmware": bodies, "message_definitions": COMMANDS,
            "message_header_sha256": sha256(definitions.encode()).hexdigest(),
            "mailboxes": MAILBOXES, "mailbox_driver": DRIVER,
            "messages": {k: int(codes[k], 16) for k in sorted(NAMES)},
            "linux_cgs_vega10_selection": {
                "source": CGS, "acg_pci_device": "0x687f", "acg_revisions": ["0xc0", "0xc1", "0xc3"],
                "acg_artifact": "amdgpu/vega10_acg_smc.bin", "default_artifact": "amdgpu/vega10_smc.bin",
                "reference_pci_ids_select_default": ["0x6860", "0x6861"]},
            "response_handling": "Both send routines log response != 1 and still return zero.",
            "unknowns": ["Exact type semantics for the discrete GPU PSP entry and signature trust",
                         "ROM SMC DPM 3.1 runtime consumption and on-card acceptance",
                         "Proprietary SMU instruction semantics and UMC PHY bit"]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--blob", type=Path, action="append", required=True)
    parser.add_argument("--rom", type=Path, action="append", required=True)
    parser.add_argument("--message-header", required=True, type=Path)
    args = parser.parse_args()
    print(json.dumps(analyze([(p.name, p.read_bytes()) for p in args.blob],
                             [read_rom(p) for p in args.rom], args.message_header.read_text()), indent=2))


if __name__ == "__main__":
    main()
