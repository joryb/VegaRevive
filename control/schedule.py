"""Pure planning for a single reservation transaction and independent GPU workloads."""

from .sysfs import BDF, number


def assign(devices, requests, occupied=None):
    occupied = set(occupied or ())
    candidates = {}
    for gpu in devices:
        identity, metrics = gpu["identity"], gpu["telemetry"]
        bdf = identity["bdf"]
        total = number(metrics.get("mem_info_vram_total"))
        used = number(metrics.get("mem_info_vram_used"))
        if (BDF.fullmatch(bdf) and gpu.get("fingerprint") and bdf not in occupied and
                total is not None and used is not None and 0 <= used <= total):
            candidates[bdf] = (total - used, number(metrics.get("numa_node")))
    jobs = set()
    for request in requests:
        name, required = request.get("job"), request.get("bytes")
        if not isinstance(name, str) or not name or name in jobs or type(required) is not int or required <= 0:
            raise ValueError("each job requires a unique name and positive integer byte count")
        jobs.add(name)
    result = []
    for request in sorted(requests, key=lambda row: (-row["bytes"], row["job"])):
        preferred = request.get("numa_node")
        possible = [(preferred is not None and preferred != node, free, bdf)
                    for bdf, (free, node) in candidates.items() if free >= request["bytes"]]
        bdf = min(possible)[2] if possible else None
        if bdf is not None:
            del candidates[bdf]
        result.append({"job": request["job"], "bdf": bdf, "status": "PLANNED" if bdf else "BLOCKED"})
    return result
