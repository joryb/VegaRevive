"""Conservative read-only policy for external cooling supervision."""


def advisory(temperatures, limits, fan_rpm, minimum_rpm, warning_margin=5000):
    if not limits or minimum_rpm <= 0 or warning_margin <= 0:
        raise ValueError("explicit thermal and tachometer limits required")
    if type(fan_rpm) is not int or fan_rpm < minimum_rpm:
        return {"action": "suspend_workload", "reason": "tachometer below floor or unavailable"}
    for name, limit in limits.items():
        actual = temperatures.get(name)
        if type(actual) is not int or actual <= 0 or actual >= limit:
            return {"action": "suspend_workload", "reason": f"missing or hot sensor: {name}"}
    if any(temperatures[name] + warning_margin >= limit for name, limit in limits.items()):
        return {"action": "request_max_external_cooling", "reason": "thermal headroom below margin"}
    return {"action": "continue", "reason": "observed sensors and tachometer within envelope"}


def fan_inventory(root, count, sources, bios_max=False):
    """Separate operator observations from unverified hwmon channels."""
    from .sysfs import BDF, SENSOR, number, read

    if type(count) is not int or count < 1:
        raise ValueError("expected a positive external fan count")
    sources = sorted(set(sources))
    if not sources or set(sources) - {"motherboard", "psu", "controller"}:
        raise ValueError("specify the external fan connections")
    if bios_max and "motherboard" not in sources:
        raise ValueError("BIOS setting requires a motherboard connection")
    report = {
        "operator_report": {"external_fans": count, "connections": sources,
                            "motherboard_setting": "maximum" if bios_max else "unspecified"},
        "onboard_gpu_inputs": [], "unassigned_inputs": [],
        "external_rpm_verified": False,
        "scope": "inventory_only",
    }
    for monitor in sorted(root.glob("hwmon*")):
        chip = read(monitor / "name")
        device = monitor / "device"
        parent = device.resolve().name
        bdf = parent if BDF.fullmatch(parent) else None
        gpu = chip in {"amdgpu", "nouveau", "radeon"} or (
            bdf and (read(device / "class") or "").startswith("0x03"))
        key = "onboard_gpu_inputs" if gpu else "unassigned_inputs"
        for path in sorted(monitor.glob("fan*_input")):
            if not SENSOR.fullmatch(path.name):
                continue
            rpm = number(read(path))
            report[key].append({
                "chip": chip, "bdf": bdf, "path": str(path),
                "label": read(path.with_name(path.name.replace("_input", "_label"))),
                "rpm": rpm if rpm is not None and rpm >= 0 else None,
            })
    return report


def main():
    import argparse
    import json
    from pathlib import Path

    parser = argparse.ArgumentParser(description="Inventory external fan wiring and Linux RPM inputs")
    parser.add_argument("--external-fans", required=True, type=int)
    parser.add_argument("--connection", required=True, action="append",
                        choices=("motherboard", "psu", "controller"))
    parser.add_argument("--bios-max", action="store_true",
                        help="record the operator's motherboard setting without changing it")
    args = parser.parse_args()
    try:
        result = fan_inventory(Path("/sys/class/hwmon"), args.external_fans,
                               args.connection, args.bios_max)
    except ValueError as exc:
        parser.error(str(exc))
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
