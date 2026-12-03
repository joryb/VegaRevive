"""Collect heterogeneous multi-GPU platform evidence and unresolved resource gates."""
import json
from pathlib import Path
from control.sysfs import PCI_ROOT, device_at, read
from .topology import discover, relations
from .hardware import resource_ranges


def inspect():
    devices = []
    for row in discover():
        device = device_at(PCI_ROOT, row["bdf"])
        resources = resource_ranges(read(device.path / "resource"))
        ranges = [r for r in resources[:6] if r["start"] and r["flags"] & 0x200]
        groups = device.path / "iommu_group"
        devices.append({**row, "bar_ranges": ranges,
                        "iommu_group": groups.resolve().name if groups.is_symlink() else None,
                        "reset_node_present": (device.path / "reset").is_file(),
                        "reset_methods": read(device.path / "reset_method"),
                        "reset_execution": "NOT_RUN",
                        "above_4g_mmio_observed": any(r["start"] >= 2**32 for r in ranges),
                        "bios_above_4g_setting": "UNKNOWN", "peer_access": "NOT_RUN"})
    occupied, conflicts = [], []
    for d in devices:
        for r in d["bar_ranges"]:
            for other, start, end in occupied:
                if other != d["bdf"] and max(r["start"], start) <= min(r["end"], end):
                    conflicts.append([other, d["bdf"]])
            occupied.append((d["bdf"], r["start"], r["end"]))
    return {"scope": "read_only_pci_inventory", "status": "FAIL" if conflicts else "PASS" if devices else "BLOCKED",
            "devices": devices, "resource_overlap_candidates": conflicts,
            "relationships": relations(devices), "multi_gpu_execution": "NOT_RUN",
            "shared_allocation": False}


if __name__ == "__main__":
    print(json.dumps(inspect(), indent=2))
