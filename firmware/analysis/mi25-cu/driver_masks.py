"""Exhaustive offline gfx9 disable_cu model for the two stock mask snapshots."""
import json
from pathlib import Path


def active(engine, request):
    # gfx_v9_0_set_user_cu_inactive_bitmap skips zero and replaces nonzero.
    user = request or int(engine["user_inactive"], 16)
    cc = int(engine["cc_inactive"], 16)
    return (~(cc | user)) & 0xffff


def analyze(boards):
    brown, green = (boards[bdf]["engines"] for bdf in ("0000:03:00.0", "0000:06:00.0"))
    if len(brown) != 4 or len(green) != 4:
        raise ValueError("Expected four engines per board")
    rows = []
    for index, (b, g) in enumerate(zip(brown, green)):
        for engine in (b, g):
            if engine["engine"] != index or active(engine, 0) != int(engine["active"], 16):
                raise ValueError("Stock mask mismatch")
        best = preserved = same_green = 0
        for request in range(65536):
            count = active(b, request).bit_count()
            best = max(best, count)
            if active(g, request) == active(g, 0):
                same_green += 1
                preserved = max(preserved, count)
        rows.append({"engine": index, "requests_checked": 65536,
                     "requests_preserving_green": same_green,
                     "brown_max": best, "brown_max_preserving_green": preserved})
    return {"scope": "offline mask arithmetic only", "engines": rows,
            "brown_max": sum(r["brown_max"] for r in rows),
            "brown_max_preserving_green": sum(r["brown_max_preserving_green"] for r in rows)}


if __name__ == "__main__":
    boards = json.loads(Path(__file__).with_name("masks.json").read_text())
    print(json.dumps(analyze(boards), indent=2))
