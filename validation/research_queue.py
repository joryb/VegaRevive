"""Deterministic research qualification dependencies; records never authorize hardware writes."""

import argparse
import json
from pathlib import Path
import re

LINUX = (
    ("board", (), "physical_board", "Record D05133 identifiers and photos"),
    ("cooling", ("board",), "physical_inspection", "Verify airflow and independent safe power"),
    ("backup", ("board", "cooling"), "triple_spi_read", "Three matching full SPI reads and external recovery"),
    ("stock_boot", ("backup",), "physical_gpu", "Boot the original board image"),
    ("pcie_bar", ("stock_boot",), "physical_gpu", "Check negotiated links, MMIO and resource errors"),
    ("amdgpu", ("pcie_bar",), "physical_gpu", "Record initialized driver and faults"),
    ("enumeration", ("amdgpu",), "physical_gpu", "Enumerate KFD and Vulkan against the same BDF"),
    ("numerical", ("enumeration",), "physical_gpu", "Native gfx900 correctness on the selected device"),
    ("stability", ("numerical",), "physical_gpu", "Sustained correctness and cooling"),
    ("runtime", ("stability",), "physical_gpu", "Separately admitted reversible tuning"),
    ("multi", ("stability",), "multi_gpu", "Qualify each physical card and transfers"),
    ("experimental_firmware", ("runtime", "backup"), "physical_gpu", "Independent authorization and regressions"),
)
WINDOWS = (
    ("board", (), "physical_board", "Record exact physical board identifiers"),
    ("backup", ("board",), "triple_spi_read", "Independent original SPI and recovery evidence"),
    ("pcie", ("backup",), "windows_gpu", "Enumerate PnP IDs, PCI resources and BDF"),
    ("driver_match", ("pcie",), "static_package", "Signed package INF matches the observed hardware IDs"),
    ("driver_install", ("driver_match",), "windows_gpu", "Operator installs an unmodified signed candidate"),
    ("driver_init", ("driver_install",), "windows_gpu", "Device has no configuration error and driver starts"),
    ("wddm", ("driver_init",), "windows_gpu", "Read dxdiag WDDM and feature levels when applicable"),
    ("vram", ("driver_init",), "windows_gpu", "Allocate and verify device-local buffers"),
    ("vulkan", ("vram",), "windows_gpu", "Selected GPU produces correct fixed outputs"),
    ("opencl", ("vram",), "windows_gpu", "Selected GPU produces correct fixed outputs"),
    ("directx", ("wddm",), "windows_gpu", "DirectX execution and correctness"),
    ("minidp", ("wddm",), "windows_gpu", "Physical monitor, EDID, hot-plug and boot display"),
    ("stability", ("vulkan", "opencl"), "windows_gpu", "Sustained workload and Event Log monitoring"),
    ("linux_regression", ("stability",), "physical_gpu", "Native Linux correctness with same original ROM"),
    ("secondary", ("linux_regression",), "windows_gpu", "Independent diagnostic GPU and MI25"),
    ("multi", ("secondary",), "multi_gpu", "One to four individually qualified devices"),
    ("universal", ("multi", "backup"), "windows_gpu", "Both operating systems and approved compatibility changes"),
)


def queue(platform, records):
    if not isinstance(records, dict) or any(not isinstance(item, dict) for item in records.values()):
        raise ValueError("qualification records must map stage IDs to objects")
    stages = {"linux": LINUX, "windows": WINDOWS}[platform]
    if set(records) - {row[0] for row in stages}:
        raise ValueError("unrecognized qualification stage ID")
    admitted = {}
    results = []
    for key, dependencies, kind, procedure in stages:
        item = records.get(key, {})
        reasons = []
        if any(dep not in admitted for dep in dependencies):
            reasons.append("missing qualified prerequisite")
        if item.get("status") != "PASS" or item.get("scope") != kind:
            reasons.append("matching physical evidence scope required")
        binding = item.get("binding", {})
        if not isinstance(binding, dict):
            binding = {}
        if not isinstance(binding, dict) or any(not isinstance(binding.get(k), str) or not binding[k]
                                               for k in ("board", "firmware_sha256", "device")):
            reasons.append("board, firmware and device identity required")
        if (not isinstance(item.get("evidence_sha256"), str)
                or not re.fullmatch(r"[a-f0-9]{64}", item["evidence_sha256"])):
            reasons.append("evidence digest required")
        if not isinstance(binding.get("firmware_sha256"), str) or not re.fullmatch(r"[a-f0-9]{64}", binding["firmware_sha256"]):
            reasons.append("firmware digest invalid")
        if any(binding != admitted[dep]["binding"] for dep in dependencies if dep in admitted):
            reasons.append("prerequisite identity differs")
        if not reasons:
            admitted[key] = item
        results.append({"id": key, "status": "PASS" if not reasons else "BLOCKED", "required_scope": kind,
                        "prerequisites": list(dependencies), "procedure": procedure, "reasons": reasons,
                        "success_criteria": "All prerequisites pass, identity matches, and required evidence passes independent review.",
                        "failure_criteria": "Incorrect output, resource or driver fault, unavailable required evidence, or changed identity.",
                        "evidence_required": ["board and device identity", "original firmware SHA-256",
                                              "test command and version", "complete result and evidence SHA-256"],
                        "recovery": "Stop workload; retain evidence; use diagnostic GPU or independent original restore.",
                        "source": "operator-supplied evidence record; physical authenticity requires review"})
    return {"platform": platform, "records": results, "qualification": "BLOCKED",
            "firmware_or_runtime_write_authority": False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("platform", choices=("linux", "windows"))
    parser.add_argument("--records", type=Path)
    args = parser.parse_args()
    try:
        records = json.loads(args.records.read_text()) if args.records else {}
        print(json.dumps(queue(args.platform, records), indent=2))
    except (ValueError, TypeError, KeyError, OSError) as exc:
        parser.exit(2, f"Qualification queue: {exc}\n")


if __name__ == "__main__":
    main()
