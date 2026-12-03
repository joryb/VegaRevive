"""Check an explicit per-GPU and host RAM budget in MiB for a media workflow."""

import argparse
import json
from pathlib import Path


def mib(value, description):
    if type(value) is not int or value < 0:
        raise ValueError(f"{description} must be a nonnegative integer in MiB")
    return value


def allocation(entry, name):
    capacity = mib(entry["capacity_mib"], f"{name} capacity")
    required = sum(mib(entry[key], f"{name} {key}") for key in (
        "weights_mib", "activation_peak_mib", "workspace_mib", "reserve_mib"))
    return {"capacity_mib": capacity, "required_mib": required, "headroom_mib": capacity - required}


def plan(layout):
    cards = layout["cards"]
    if not isinstance(cards, dict) or not 1 <= len(cards) <= 4:
        raise ValueError("provide explicit allocations for one to four cards")
    host = layout["host"]
    host_mem = allocation(host, "host RAM")
    gpu_mem = {name: allocation(entry, name) for name, entry in cards.items()}
    fits = all(entry["headroom_mib"] >= 0 for entry in [host_mem, *gpu_mem.values()])
    return {"status": "BUDGET_FITS" if fits else "BUDGET_EXCEEDED", "gpu_execution": "NOT_RUN",
            "aggregate_card_capacity_mib": sum(entry["capacity_mib"] for entry in gpu_mem.values()),
            "cards": gpu_mem, "host": host_mem}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("layout", type=Path)
    args = parser.parse_args()
    try:
        result = plan(json.loads(args.layout.read_text()))
    except (OSError, TypeError, KeyError, ValueError) as exc:
        parser.exit(2, f"Invalid allocation: {exc}\n")
    print(json.dumps(result, sort_keys=True, indent=2))
    return 0 if result["status"] == "BUDGET_FITS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
