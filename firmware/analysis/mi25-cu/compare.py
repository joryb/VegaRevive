"""Read archived images only. No device or firmware writes."""

import argparse
import json
import re
from itertools import product
from pathlib import Path

from firmware.parser.__main__ import catalog, comparison, identity, read_rom


def simulate(cmd, param, disabled):
    # Interpret just the opcodes in this observed ATOM command, with mock register storage.
    pc = 6
    ws = {}
    regs = {}
    cmp = 0

    def take(n):
        nonlocal pc
        x = int.from_bytes(cmd[pc : pc + n], "little")
        pc += n
        return x

    def load(t, i):
        if t == 0:
            if i == 0:
                return regs.get(i, 0)
            assert i == 1 and regs[0] == 0x226F
            return disabled << 16
        if t == 1:
            assert i == 0
            return param
        if t == 2:
            if i == 0x44:
                return 1 << ws[0x43]
            return ws.get(i, 0)
        if t == 4:
            return int.from_bytes(cmd[ws[0x42] + i : ws[0x42] + i + 4], "little")
        raise ValueError(t)

    results = []
    for step in range(3000):
        op = take(1)
        if op == 0x5B:
            return results
        if op == 0x37:
            assert take(2) == 0
            continue
        if op == 0x66:
            assert take(1) == 255
            ws[0x42] = 0
            continue
        if op in (0x45, 0x47, 0x49):
            dest = take(2)
            if {0x45: cmp < 0, 0x47: cmp <= 0, 0x49: cmp != 0}[op]:
                pc = dest
            continue
        assert op in (1, 3, 0xF, 0x15, 0x2D, 0x33, 0x3E, 0x4C, 0x56), hex(op)
        attr = take(1)
        align = (attr >> 3) & 7
        typ = attr & 7
        size = (32, 16, 16, 16, 8, 8, 8, 8)[align]
        mask = (1 << size) - 1
        srcshift = (0, 0, 8, 16, 0, 8, 16, 24)[align]
        shift = (attr >> 6) * 8
        d = 0 if op == 1 else 2
        index = take(2 if d == 0 else 1)
        old = 0 if op == 1 else load(d, index)
        left = (old >> shift) & mask
        if op == 0x56:
            val = 0
        elif op == 0x15:
            val = left << take(1)
        else:
            right = (
                take(size // 8)
                if typ == 5
                else (load(typ, take(2 if typ in (0, 4) else 1)) >> srcshift) & mask
            )
            if op == 0x3E:
                cmp = left - right
                continue
            if op == 0x4C:
                cmp = left & right
                continue
            val = {
                1: right,
                3: right,
                0xF: left | right,
                0x2D: left + right,
                0x33: left - right,
            }[op]
        result = (old & ~(mask << shift)) | ((val & mask) << shift)
        (ws if d == 2 else regs)[index] = result
        if d == 0 and index == 1:
            assert regs[0] == 0x2270
            results.append(((regs[0xC200] >> 16) & 0xFF, result >> 16))
    raise ValueError("loop")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    labels = ["brown", "green", "WX-AMD", "WX-HP"]
    for label in labels:
        parser.add_argument(label, type=Path)
    parser.add_argument(
        "--output", type=Path, required=True, help="New private output directory"
    )
    args = parser.parse_args()
    paths = {k: getattr(args, k) for k in labels}
    expected = json.loads(Path(__file__).with_name("summary.json").read_text())
    roms = {k: read_rom(p) for k, p in paths.items()}
    for label, (_, report) in roms.items():
        if report["sha256"] != expected[label]["sha256"]:
            parser.error(f"{label} does not match the reviewed firmware digest")
    args.output.mkdir(mode=0o700)

    def save(name, obj):
        (args.output / name).write_text(json.dumps(obj, indent=2) + "\n")

    records = {}
    for k, (raw, r) in roms.items():
        cat = catalog(r)

        def table(n):
            return next(v for key, v in cat.items() if key.startswith(n + "."))

        def data(v):
            return raw[v["offset"] : v["offset"] + v["size"]]

        def val(v, name):
            return v["fields"][name]["value"]

        pp = {s["name"]: s for s in table("atom.data.0f")["children"]}
        init = data(table("atom.command.00"))
        call = data(table("atom.command.3d"))
        assert init[96:98] == b"\x52\x3d"
        rec = {
            "file": paths[k].name,
            "size": len(raw),
            "sha256": r["sha256"],
            "identity": identity(r),
            "vbios": re.search(rb"113-D[0-9]+-[A-Z0-9]+", raw).group().decode(),
            "paths": val(table("atom.data.16"), "path_count"),
            "fan_parameters": val(pp["fan"], "fan_parameters"),
            "gfx_MHz": [val(x, "clock") / 100 for x in pp["gfxclk"]["children"]],
            "power_tune": {
                n: x["value"] for n, x in pp["power_tune"]["fields"].items()
            },
            "HBM": val(table("atom.data.1c")["children"][0], "dram_part_number"),
            "table_hashes": {
                n: v["sha256"] for n, v in cat.items() if n.startswith("atom.")
            },
            "extra_cu_routine": call.endswith(bytes.fromhex("52 20 5b")),
        }
        if rec["extra_cu_routine"]:
            assert call[-10:-7] == bytes.fromhex("02 05 00")
            param = int.from_bytes(call[-7:-3], "little")
            cmd = data(table("atom.command.20"))
            rec["command_parameter"] = hex(param)
            rec["simulated_user_masks_by_assumed_inactive_mask"] = {
                hex(m): [(i, hex(t)) for i, t in simulate(cmd, param, m)]
                for m in [0, 1, 3, 0x8000, 0xC000]
            }
            assert simulate(cmd, param, 0) == [(i, 0xC000) for i in range(4)]
        if k == "WX-HP":
            assert not any(raw[262144:])
        records[k] = rec
        print(
            k,
            rec["vbios"],
            rec["paths"],
            rec.get("simulated_user_masks_by_assumed_inactive_mask"),
        )
    save("summary.json", records)
    for mi, wx in product(["brown", "green"], ["WX-AMD", "WX-HP"]):
        save(mi + "-vs-" + wx + ".json", comparison(*roms[mi], *roms[wx]))


if __name__ == "__main__":
    main()
