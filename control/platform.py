"""Platform-neutral telemetry with explicitly unavailable Windows sensor values."""
import json
from .sysfs import inventory


def windows_report(path):
    if path.is_symlink() or not path.is_file() or path.stat().st_size > 8 * 1024**2:
        raise ValueError("bounded regular Windows diagnostic report required")
    report = json.loads(path.read_text(encoding="utf-8-sig"))
    if report.get("schema") != 1 or report.get("scope") != "windows_read_only_observation":
        raise ValueError("unsupported Windows telemetry schema")
    devices = report.get("devices")
    if not isinstance(devices, list) or any(not isinstance(d, dict) for d in devices):
        raise ValueError("Windows report devices must be objects")
    return {"platform": "windows", "scope": "imported_operator_observation", "live": False,
            "devices": [{**d, "hardware_qualification": "NOT_RUN"} for d in devices],
            "hardware_controls": "BLOCKED"}


def linux_report():
    return {"platform": "linux", "scope": "live_sysfs", "devices": inventory()["devices"],
            "hardware_controls": "BLOCKED"}
