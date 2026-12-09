"""Discover PCIe and NUMA relationships and estimate non-unified workload placement."""

import argparse
from itertools import combinations
import json
from pathlib import Path
import re

from control.sysfs import ControlError, PCI_ROOT, inventory, number, read
from control.sysfs import device_at

LINK = re.compile(r"([0-9]+(?:\.[0-9]+)?) GT/s(?: PCIe)?")


def discover():
    from validation.qualify import capture_inventory
    result = []
    for row in inventory()["devices"]:
        ident = row["identity"]
        if ident["device"] not in ("0x6860", "0x6861"):
            continue
        current = capture_inventory(device_at(PCI_ROOT, ident["bdf"]))
        data = row["telemetry"]
        capacity = number(data.get("mem_info_vram_total"))
        used = number(data.get("mem_info_vram_used"))
        speed = LINK.fullmatch(data.get("current_link_speed") or "")
        link_width = number(data.get("current_link_width"))
        result.append({"bdf": ident["bdf"], "fingerprint": row["fingerprint"], "pci_id": ident["device"],
                       "vbios_version": ident["vbios_version"], "numa_node": number(data.get("numa_node")),
                       "root": current["physical_root"], "upstream": current["upstream_pci"],
                       "link_width": link_width, "link_speed_gtps": float(speed[1]) if speed else None,
                       "bar0_bytes":current["resources"][0]["bytes"] if current["resources"] else None,
                       "visible_vram_bytes":number(data.get("mem_info_vis_vram_total")),
                       "max_link_width":number(data.get("max_link_width")),
                       "max_link_speed":data.get("max_link_speed"),
                       "aer": {name: read(device_at(PCI_ROOT,ident["bdf"]).path/name)
                               for name in ("aer_dev_correctable","aer_dev_nonfatal","aer_dev_fatal")
                               if (device_at(PCI_ROOT,ident["bdf"]).path/name).is_file()},
                       "memory_bar_bytes": sum(bar["bytes"] for bar in current["resources"][:6]
                                               if bar["flags"] & 0x200 and bar["start"]),
                       "access":row.get("access"),"identity":ident,
                       "total_vram_bytes": capacity,
                       "free_vram_bytes": capacity - used if capacity is not None and used is not None
                                          and 0 <= used <= capacity else None})
    return result


def relations(devices):
    def shared(a, b, key):
        v, w = a.get(key), b.get(key)
        return None if v is None or w is None or v == -1 or w == -1 else v == w
    return [{"devices": [left["bdf"], right["bdf"]], "same_root": shared(left, right, "root"),
             "same_numa": shared(left, right, "numa_node"), "p2p": "NOT_RUN",
             "host_mediated": "UNMEASURED"} for left, right in combinations(devices, 2)]


def choose(devices, job):
    electrical = None
    if 'electrical_budget' in job:
        from control.electrical import ElectricalBudget
        electrical = ElectricalBudget(job['electrical_budget']).assess(devices)
        if electrical['status'] != 'PASS':
            return {'status': 'BLOCKED', 'reason': electrical['reason'], 'electrical': electrical}
    count = job["gpus"]
    shards = job["per_gpu_bytes"]
    if type(count) is not int or not 1 <= count <= 8 or not isinstance(shards, list) or len(shards) != count:
        raise ValueError("expected one explicit allocation per selected device")
    values = (*shards, job["host_free_bytes"], job["host_staging_bytes"], job["minimum_link_width"])
    if any(type(i) is not int or i < 0 for i in values) or any(size < 1 for size in shards):
        raise ValueError("invalid capacities or PCIe width")
    if job["host_staging_bytes"] > job["host_free_bytes"]:
        return {"status": "BLOCKED", "reason": "host staging exceeds available RAM"}
    mode = job["data_path"]
    if mode not in ("independent", "host-mediated"):
        return {"status": "BLOCKED", "reason": "physical P2P qualification is not available"}
    if mode == "host-mediated" and job["host_staging_bytes"] == 0:
        return {"status": "BLOCKED", "reason": "host-mediated execution requires a staging allocation"}
    if len(devices) > 8 or len({gpu['bdf'] for gpu in devices}) != len(devices):
        raise ValueError("at most eight unambiguous devices are supported")
    include, exclude = job.get('include', []), job.get('exclude', [])
    if not isinstance(include, list) or not isinstance(exclude, list):
        raise ValueError("explicit device inclusion and exclusion lists required")
    from control.sysfs import BDF
    if any(not isinstance(item, str) or not BDF.fullmatch(item) for item in include+exclude):
        raise ValueError("canonical selected PCI addresses required")
    candidates = {}
    for gpu in devices:
        if gpu.get('access') is not None:
            from control.access import accessible
            if not accessible(gpu):continue
        if gpu['bdf'] in exclude or (include and gpu['bdf'] not in include):
            continue
        free, width = gpu.get("free_vram_bytes"), gpu.get("link_width")
        if gpu.get("fingerprint") and type(free) is int and type(width) is int and width >= job["minimum_link_width"]:
            candidates[gpu["bdf"]] = gpu
    requested = sorted(enumerate(shards), key=lambda item: (-item[1], item[0]))
    selections = []
    for subset in combinations(candidates.values(), count):
        pool = sorted(subset, key=lambda x: (-x["free_vram_bytes"], x["bdf"]))
        if any(gpu["free_vram_bytes"] < needed for gpu, (_, needed) in zip(pool, requested)):
            continue
        links = relations(pool)
        score = (sum(pair["same_root"] is True for pair in links) if mode == "host-mediated" else 0,
                 sum(pair["same_numa"] is True for pair in links) if mode == "host-mediated" else 0,
                 sum(gpu["link_width"] for gpu in pool))
        selections.append((score, pool))
    if not selections:
        return {"status": "BLOCKED", "reason": "no individually fitting and identified device assignment"}
    _, pool = max(selections, key=lambda item: item[0])
    return {"status": "PLANNED", "scope": "placement estimate", "data_path": mode, "link_relations": relations(pool),
            **({'electrical': electrical} if electrical is not None else {}),
            "assignment": [{"shard_index": index, "bdf": gpu["bdf"], "bytes": needed}
                           for gpu, (index, needed) in zip(pool, requested)],
            "gpu_execution": "NOT_RUN"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--job", type=Path)
    args = parser.parse_args()
    try:
        entries = discover()
        output = {"devices": entries, "links": relations(entries)}
        if args.job:
            output["placement"] = choose(entries, json.loads(args.job.read_text()))
        print(json.dumps(output, indent=2))
    except (ValueError, KeyError, ControlError, OSError) as exc:
        parser.exit(2, f"Topology: {exc}\n")


if __name__ == "__main__":
    main()
