"""Use stock PCI identities, archived VBIOS hashes and DRM masks to test the selector."""
import ctypes as ct
import json
from pathlib import Path
import subprocess
import tempfile

here = Path(__file__).resolve().parent
masks = json.loads((here.parent / "masks.json").read_text())
summary = json.loads((here.parent / "summary.json").read_text())


def board(bdf, color):
    pci = Path("/sys/bus/pci/devices") / bdf
    fields = ["vendor", "device", "subsystem_vendor", "subsystem_device", "revision"]
    ids = [int((pci / name).read_text(), 16) for name in fields]
    if (pci / "vbios_version").read_text().strip() != summary[color]["vbios"]:
        raise ValueError("Unexpected firmware")
    rows = masks[bdf]
    digest = bytes.fromhex(summary[color]["sha256"])
    active = [int(r["active"], 16) for r in rows["engines"]]
    return [bdf.encode(), *ids, digest, rows["total"], (ct.c_uint * 4)(*active)]


with tempfile.TemporaryDirectory() as tmp:
    out = Path(tmp) / "selector.so"
    subprocess.run(["gcc-13", "-Wall", "-Werror", "-shared", "-fPIC", "-x", "c",
                    "-", "-o", out], cwd=here, check=True, text=True, input="""
#include <stdbool.h>
#include <string.h>
#include "vr155.h"
bool select_card(const char *b, unsigned int v, unsigned int d, unsigned int sv,
                 unsigned int sd, unsigned int rev, const unsigned char *digest,
                 unsigned int n, const unsigned int *masks)
{ return vr155_candidate(b, v, d, sv, sd, rev, digest, n, masks); }
""")
    match = ct.CDLL(str(out)).select_card
    match.restype = ct.c_bool
    match.argtypes = [ct.c_char_p, *([ct.c_uint] * 5), ct.c_char_p,
                      ct.c_uint, ct.POINTER(ct.c_uint)]
    brown = board("0000:03:00.0", "brown")
    green = board("0000:06:00.0", "green")
    if not match(*brown) or match(*green):
        raise RuntimeError("Board selection failed")
    for index in range(len(brown)):
        changed = brown.copy()
        changed[index] = green[index] if index in (0, 6, 8) else brown[index] ^ 1
        if match(*changed):
            raise RuntimeError(f"Accepted changed field {index}")
    for index in range(4):
        brown[-1][index] ^= 1
        if match(*brown):
            raise RuntimeError(f"Accepted changed engine {index}")
        brown[-1][index] ^= 1
    print("PASS: stock brown selected, green and 13 altered inputs rejected")
