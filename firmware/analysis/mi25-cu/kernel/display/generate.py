"""Generate a private C header from the two reviewed local images."""
import hashlib
import sys
from pathlib import Path


def load(path, digest):
    data = Path(path).read_bytes()
    if hashlib.sha256(data).hexdigest() != digest:
        raise ValueError("Image digest mismatch")
    return data


green = load(sys.argv[1], "8b95af527918dac81969c5dd9af97803beaf5262d7a06812a43db0834a31a616")
hp = load(sys.argv[2], "f349ff60f39c98c62a6f89842bb9ca29231174b1a840f1af16811e89da831779")
table = hp[38026:38026 + 313]
if (green[0x8ede:0x8ee0] != bytes.fromhex("4894") or
        green[37960:37968] != bytes.fromhex("0800010400000000") or
        table[:8] != bytes.fromhex("39010104c80e0900")):
    raise ValueError("Table layout mismatch")
for key, value in (("vr_green_hash", hashlib.sha256(green).digest()), ("vr_paths", table)):
    print("static const u8 " + key + "[] = {")
    for i in range(0, len(value), 12):
        print("\t" + ", ".join(hex(x) for x in value[i:i+12]) + ",")
    print("};")
