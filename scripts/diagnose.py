#!/usr/bin/env python3
"""Read Linux PCI topology and amdgpu telemetry without changing settings."""

import argparse
import json
import os
import platform
import shutil
from pathlib import Path


def read(path):
    try:
        return path.read_text().strip()
    except (OSError, UnicodeError):
        return None


def attribute_map(directory, names):
    return {name: read(directory / name) for name in names.split()}


def scan(root, device_root):
    devices = []
    for dev in sorted(root.glob("*")):
        if read(dev / "vendor") != "0x1002" or not (read(dev / "class") or "").startswith("0x03"):
            continue
        fields = attribute_map(dev, "vendor device subsystem_vendor subsystem_device class numa_node "
                                    "current_link_speed current_link_width max_link_speed max_link_width "
                                    "mem_info_vram_total mem_info_vram_used gpu_busy_percent vbios_version "
                                    "pp_dpm_sclk pp_dpm_mclk")
        sensors = []
        for hwmon in sorted((dev / "hwmon").glob("hwmon*")):
            row = {"name": read(hwmon / "name")}
            for file in sorted(hwmon.glob("*")):
                name = file.name
                if name.startswith(("temp", "power", "freq", "fan")) and name.endswith(
                    ("_input", "_label", "_average", "_cap", "_cap_min", "_cap_max", "_crit")
                ):
                    row[name] = read(file)
            sensors.append(row)
        bdf = dev.name
        driver = (dev / "driver").resolve().name if (dev / "driver").is_symlink() else None
        group = (dev / "iommu_group").resolve().name if (dev / "iommu_group").is_symlink() else None
        parent_chain = [p.name for p in dev.resolve().parents if (p / "vendor").is_file()]
        devices.append({"bdf": bdf, "driver": driver, "iommu_group": group, "upstream_pci": parent_chain,
                        "mi25_candidate": fields["device"] == "0x6860", "pci_amdgpu": fields, "hwmon": sensors})
    kfd = device_root / "kfd"
    return {"amd_gpu_devices": devices, "kfd_present": kfd.exists(),
            "kfd_read_write_access": os.access(kfd, os.R_OK | os.W_OK)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    tools = {cmd: shutil.which(cmd) for cmd in ("hipcc", "rocminfo", "vulkaninfo", "clang", "cmake", "glslc")}
    os_metadata = platform.freedesktop_os_release()
    report = {"schema_version": 1, "os": os_metadata, "kernel": platform.release(),
              "tools": tools, **scan(Path("/sys/bus/pci/devices"), Path("/dev"))}
    candidates = [gpu for gpu in report["amd_gpu_devices"] if gpu["mi25_candidate"]]
    report["validation"] = {
        "ubuntu_24_04": "PASS" if (os_metadata.get("ID"), os_metadata.get("VERSION_ID")) == ("ubuntu", "24.04") else "FAIL",
        "mi25_candidate_enumeration": "PASS" if candidates else "BLOCKED",
        "physical_mi25_board_identity": "NOT_TESTED",
        "native_gfx900_execution": "NOT_TESTED" if candidates and tools["hipcc"] else "BLOCKED",
        "measured_compute_performance": "NOT_TESTED",
    }
    output = json.dumps(report, indent=2) + "\n"
    if args.output:
        with args.output.open("x") as handle:
            handle.write(output)
    else:
        print(output, end="")


if __name__ == "__main__":
    main()
