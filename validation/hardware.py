"""VR-H01–H07 evidence gates; records never authorize writes."""

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
import re
import shutil
import signal
import stat
import subprocess
import tempfile
import time
from datetime import datetime, timezone

from control.sysfs import ControlError, PCI_ROOT, device_at, inventory, number, read
from firmware.parser.__main__ import read_rom
from firmware.patcher.__main__ import verify_reads

PROJECT = Path(__file__).resolve().parents[1]
REFERENCE = "9d00a3517f5dc998684237dca314df52bee1d0f1d04d082b2bf928351c2b8f26"
TASKS = {
    "VR-H01": ((), "Stock PCI inventory and BAR evidence"),
    "VR-H02": (("VR-H01",), "Physical original intake and recovery evidence"),
    "VR-H03": (("VR-H02",), "Stock native HIP and RADV correctness"),
    "VR-H04": (("VR-H03",), "Stock runtime tuning separately authorized"),
    "VR-H05": (("VR-H02", "VR-H03", "VR-H04"), "Pro, MiniDP and GOP validation"),
    "VR-H06": (("VR-H05",), "Hybrid validation"),
    "VR-H07": (("VR-H03",), "Multi-GPU stock baseline and resource checks"),
}


def queue(completed):
    return [{"id": key, "dependencies": list(deps), "task": label,
             "status": "PASS" if key in completed else
                       "NOT_RUN" if all(item in completed for item in deps) else "BLOCKED",
             "missing": [item for item in deps if item not in completed]}
            for key, (deps, label) in TASKS.items()]


def resource_ranges(raw):
    result = []
    for row in (raw or "").splitlines():
        parts = row.split()
        if len(parts) != 3:
            return []
        try:
            low, high, flags = (int(field, 16) for field in parts)
        except ValueError:
            return []
        if low < 0 or high < low or flags < 0:
            return []
        result.append({"start": low, "end": high, "flags": flags,
                       "bytes": high - low + 1 if low or high else 0})
    return result


def versions():
    result = {"kernel": platform.release(), "platform": platform.freedesktop_os_release()}
    for name in ("hipcc", "glslc", "lspci"):
        path = shutil.which(name)
        if not path:
            result[name] = None
            continue
        args = [path, "--version"]
        try:
            capture = subprocess.run(args, capture_output=True, text=True, timeout=12)
            result[name] = {"path": path, "exit_code": capture.returncode,
                            "version": (capture.stdout or capture.stderr)[:1000].strip()}
        except (OSError, subprocess.TimeoutExpired) as exc:
            result[name] = {"path": path, "reason": str(exc)}
    return result


def snapshot(device, software=None):
    device_report = device.snapshot()
    return {
        "access":device_report.get("access"),"identity": device_report["identity"], "fingerprint": device_report["fingerprint"],
        "resources": resource_ranges(read(device.path / "resource")),
        "sensors": device_report["hwmon"], "telemetry": device_report["telemetry"],
        "iommu_group": device.path.joinpath("iommu_group").resolve().name
                       if device.path.joinpath("iommu_group").is_symlink() else None,
        "versions": software or versions(),
        "aperture": aperture({"resources": resource_ranges(read(device.path / "resource")), "telemetry": device_report["telemetry"]}),
    }


def aperture(report):
    """Report the CPU-visible aperture separately from VRAM allocation capability.

    Small BAR is not a universal KFD failure. Large allocations and P2P must be
    tested using their collectors; neither mapped size nor a checksum proves it.
    """
    resources=report.get('resources',[])
    bar0=resources[0] if resources else {}
    telemetry=report.get('telemetry',{})
    total=number(telemetry.get('mem_info_vram_total'))
    visible=number(telemetry.get('mem_info_vis_vram_total'))
    total=total if total is not None and total>0 else None
    visible=visible if visible is not None and visible>=0 and (total is None or visible<=total) else None
    assigned=bool(bar0.get('start') and bar0.get('bytes') and bar0.get('flags',0)&0x200)
    return {'bar0_assigned':assigned,'bar0_bytes':bar0.get('bytes'),
            'total_vram_bytes':total,'visible_vram_bytes':visible,
            'full_visible_aperture':None if total is None or visible is None else visible>=total,
            'allocation_correctness':'NOT_RUN','p2p':'NOT_RUN',
            'warning':'CPU-visible aperture may be smaller than VRAM. Qualify large allocations, transfers and P2P separately.'}


def pass_h01(report):
    # IORESOURCE_MEM=0x200. PCI BARs are the first six resource slots.
    return (report["identity"]["device"] == "0x6860" and
            bool(report["fingerprint"]) and
            aperture(report)["bar0_assigned"])


def intake(paths, expected_capacity):
    raw, report, identity = verify_reads(paths)
    if type(expected_capacity) is not int or expected_capacity != len(raw):
        raise ControlError("physical SPI capacity must match the three full reads")
    return {"firmware_sha256": sha256(raw).hexdigest(), "bytes": len(raw), "pci": identity,
            "read_digests": [report["sha256"]] * len(paths),
            "matches_public_reference": report["sha256"] == REFERENCE,
            "scope": "digest agreement and format; physical independence operator attested"}


def ensure_attestation(value):
    wanted = ("operator_attests_independent_reads", "operator_verified_external_recovery",
              "operator_verified_board_identity")
    if not isinstance(value, dict) or not all(value.get(key) is True for key in wanted):
        raise ControlError("explicit independent-read, recovery and board attestations required")
    if not isinstance(value.get("board_label"), str) or not value["board_label"].strip():
        raise ControlError("missing physical board label")


def check_live(device, state):
    if state.get("binding") != device.fingerprint() or state.get("bdf") != device.evidence()["bdf"]:
        raise ControlError("saved validation evidence belongs to a different live card or BDF")


def attended_checks(device, state, options):
    if not options or not options["attended"]:
        raise ControlError("only explicitly attended correctness tests may run")
    bdf = state["bdf"]
    if options["hip_index"] is None or options["hip_index"] < 0 or options["original"] is None:
        raise ControlError("HIP index and the original ROM are required")
    _, rom = read_rom(options["original"])
    if rom["sha256"] != state["completed"]["VR-H02"]["evidence"]["firmware_sha256"]:
        raise ControlError("original ROM SHA-256 differs from the recorded physical three-read evidence")
    temp, rpm, tach = options["max_temp"], options["min_rpm"], options["tach"]
    if (type(temp) is not int or not 0 < temp <= 90000 or type(rpm) is not int or rpm <= 0 or
            tach is None or not re.fullmatch(r"/sys/class/hwmon/hwmon\d+/fan\d+_input", str(tach))):
        raise ControlError("attended run needs a temperature ceiling and a verified external hwmon tachometer")
    samples = []

    def monitor():
        check_live(device, state)
        temperatures = device.temperatures()
        fan = number(read(tach))
        power = device.power()
        if not temperatures or any(not 0 < n < temp for n in temperatures.values()) or fan is None or fan < rpm or power is None:
            raise ControlError("thermal, power or tachometer evidence missing or outside the requested limits")
        samples.append({"monotonic": time.monotonic(), "temperature_mC": temperatures,
                        "external_rpm": fan, "power": power})

    commands = [([str(PROJECT / "hip/run-smoke.sh"), str(options["hip_index"]), bdf], "hip"),
                ([str(PROJECT / "kernels/run-vulkan-probe.sh"), bdf], "vulkan")]
    outcomes = []
    for argv, backend in commands:
        monitor()
        with tempfile.TemporaryFile() as stdout, tempfile.TemporaryFile() as stderr:
            with subprocess.Popen(argv, stdout=stdout, stderr=stderr, start_new_session=True) as proc:
                start = time.monotonic()
                try:
                    while proc.poll() is None:
                        monitor()
                        if time.monotonic() - start > 180:
                            raise ControlError(f"{backend} correctness probe timed out")
                        time.sleep(0.25)
                except BaseException:
                    try:
                        os.killpg(proc.pid, signal.SIGKILL)
                    except ProcessLookupError:
                        pass
                    raise
            stdout.seek(0)
            stderr.seek(0)
            output, error = stdout.read(8193), stderr.read(8192).decode(errors="replace")
            monitor()
        try:
            report = json.loads(output) if len(output) <= 8192 else None
        except ValueError:
            report = None
        valid = (isinstance(report, dict) and report.get("status") == "PASS" and
                 (report.get("bdf") == bdf and report.get("architecture") == "gfx900"
                  if backend == "hip" else report.get("backend") == "vulkan-amd-explicit-pci"))
        outcomes.append({"backend": backend, "argv": argv, "exit_code": proc.returncode,
                         "stderr": error, "report": report})
        if proc.returncode != 0 or not valid:
            return {"status": "BLOCKED" if proc.returncode == 2 else "FAIL", "samples": samples,
                    "outcomes": outcomes, "reason": "probe did not return matching numerical PASS evidence"}
    return {"status": "PASS", "samples": samples, "outcomes": outcomes,
            "operator_bound_spi_sha256": rom["sha256"], "live_rom_hash_status": "NOT_RUN",
            "scope": "short attended correctness only"}


def stage(device, state, task, notice=None, fixture_paths=None, expected_capacity=None, options=None):
    completed = state["completed"]
    row = next(item for item in queue(completed) if item["id"] == task)
    if row["missing"]:
        return {**row, "status": "BLOCKED", "reason": "prerequisite evidence is pending"}
    if task == "VR-H01":
        observed = snapshot(device)
        return {**row, "status": "PASS" if pass_h01(observed) else "BLOCKED",
                "evidence": observed, "scope": "sysfs stock PCIR candidate and assigned MMIO BAR"}
    check_live(device, state)
    if task == "VR-H02":
        try:
            ensure_attestation(notice or {})
            evidence = intake(fixture_paths or [], expected_capacity)
        except (OSError, ValueError, ControlError) as exc:
            return {**row, "status": "BLOCKED", "reason": str(exc)}
        return {**row, "status": "PASS", "evidence": evidence, "attestation": notice}
    if task == "VR-H03":
        try:
            return {**row, **attended_checks(device, state, options)}
        except (OSError, ValueError, ControlError) as exc:
            return {**row, "status": "BLOCKED", "reason": str(exc)}
    return {**row, "status": "BLOCKED",
            "reason": "this runner does not certify unattended GPU execution or experimental firmware",
            "manual_procedure": "docs/HARDWARE_VALIDATION.md"}


def load_state(path):
    try:
        fd = os.open(path, os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW)
    except FileNotFoundError:
        return {"schema_version": 1, "binding": None, "bdf": None, "completed": {}, "attempts": []}
    with os.fdopen(fd, "rb") as handle:
        if not stat.S_ISREG(os.fstat(handle.fileno()).st_mode):
            raise ValueError("validation report must be a regular file")
        raw = handle.read(8 * 1024 * 1024 + 1)
    if len(raw) > 8 * 1024 * 1024:
        raise ValueError("validation report too large")
    state = json.loads(raw)
    if (not isinstance(state, dict) or state.get("schema_version") != 1 or
            not isinstance(state.get("completed"), dict) or not isinstance(state.get("attempts"), list) or
            any(key not in TASKS or not isinstance(item, dict) or item.get("status") != "PASS"
                for key, item in state["completed"].items())):
        raise ValueError("invalid validation report")
    return state


def save_state(path, value):
    if path.is_symlink():
        raise ValueError("validation report cannot be a symbolic link")
    if path.exists() and not stat.S_ISREG(path.stat().st_mode):
        raise ValueError("validation report must be a regular file")
    with tempfile.NamedTemporaryFile(dir=path.parent, mode="w", delete=False) as file:
        candidate = Path(file.name)
        json.dump(value, file, indent=2)
        file.write("\n")
        file.flush()
        os.fsync(file.fileno())
    candidate.replace(path)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("discover")
    update = sub.add_parser("record")
    update.add_argument("step", choices=TASKS)
    update.add_argument("bdf")
    update.add_argument("report", type=Path)
    update.add_argument("--read", dest="reads", type=Path, action="append")
    update.add_argument("--spi-bytes", type=int)
    update.add_argument("--attestation", type=Path)
    update.add_argument("--attended", action="store_true")
    update.add_argument("--hip-index", type=int)
    update.add_argument("--original", type=Path)
    update.add_argument("--max-temp", type=int, help="required temperature ceiling in millidegrees C")
    update.add_argument("--min-rpm", type=int)
    update.add_argument("--tach", type=Path, help="external tachometer sysfs input")
    args = parser.parse_args()
    try:
        if args.command == "discover":
            print(json.dumps({"inventory": inventory(), "versions": versions(), "queue": queue({})}, indent=2))
            return
        device = device_at(PCI_ROOT, args.bdf)
        notice = json.loads(args.attestation.read_text()) if args.attestation else None
        from control.trial import lock
        lockdir = args.report.with_name(args.report.name + ".lock")
        with lock(lockdir):
            state = load_state(args.report)
            if state["binding"] is not None:
                check_live(device, state)
            result = stage(device, state, args.step, notice, args.reads, args.spi_bytes, vars(args))
            result["recorded_at"] = datetime.now(timezone.utc).isoformat()
            if result["status"] == "PASS" and args.step == "VR-H01":
                state.update(binding=result["evidence"]["fingerprint"], bdf=args.bdf)
            if result["status"] == "PASS":
                state["completed"][args.step] = result
            state["attempts"].append(result)
            state["queue"] = queue(state["completed"])
            save_state(args.report, state)
        print(json.dumps(result, indent=2))
        if result["status"] != "PASS":
            raise SystemExit(2)
    except (KeyError, TypeError, OSError, ValueError, ControlError) as exc:
        parser.exit(2, f"Hardware gate error: {exc}\n")


if __name__ == "__main__":
    main()
