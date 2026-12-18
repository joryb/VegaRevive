"""Model the brown command in memory only. Never output an image or touch a device."""
import argparse
import json
from pathlib import Path

from compare import catalog, read_rom, simulate


def inspect_image(path, digest):
    raw, report = read_rom(path)
    if report["sha256"] != digest:
        raise ValueError("Unexpected image digest")
    tables = catalog(report)

    def table(prefix):
        return next(v for k, v in tables.items() if k.startswith(prefix + "."))

    pp = {v["name"]: v for v in table("atom.data.0f")["children"]}

    def values(name, field):
        return [row["fields"][field]["value"] for row in pp[name]["children"]]

    data = {name: values(name, "voltage_raw") for name in ("vddc", "vddmem", "vddci")}
    data["gfx_MHz"] = [n / 100 for n in values("gfxclk", "clock")]
    data["indices"] = values("gfxclk", "voltage_index")
    return raw, table, data


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("brown", type=Path)
    parser.add_argument("green", type=Path)
    args = parser.parse_args()
    expected = json.loads(Path(__file__).with_name("summary.json").read_text())
    raw, table, brown = inspect_image(args.brown, expected["brown"]["sha256"])
    _, _, green = inspect_image(args.green, expected["green"]["sha256"])
    if any(brown[k] != green[k] for k in ("vddc", "vddmem", "vddci", "indices")):
        raise ValueError("Unexpected voltage lookup differences")

    def command(name):
        t = table("atom.command." + name)
        return raw[t["offset"] : t["offset"] + t["size"]]

    caller = bytearray(command("3d"))
    routine = command("20")
    results = {"scope": "offline simulation only", "brown": brown, "green": green}
    for target in (14, 16):
        # Change only the target field in the temporary command copy.
        caller[-5] = target
        param = int.from_bytes(caller[-7:-3], "little")
        rows = {}
        for mask in (0, 1, 3, 0x8000, 0xc000):
            writes = simulate(routine, param, mask)
            observed = [[i, hex(v)] for i, v in writes]
            if target == 14:
                stock = expected["brown"]["simulated_user_masks_by_assumed_inactive_mask"]
                if observed != stock[hex(mask)]:
                    raise ValueError("Baseline simulation mismatch")
            elif writes:
                raise ValueError("Unexpected simulated mask write")
            # Assume equal hardware masks on all engines and no other user masks.
            active = [0xffff ^ mask] * 4
            for engine, disabled in writes:
                active[engine] &= ~disabled
            rows[hex(mask)] = sum(v.bit_count() for v in active)
        results[f"modeled_CUs_target_{target}_by_initial_mask_per_engine"] = rows
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
