"""Read-only first-boot qualification with an attended Stock execution gate."""

import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import signal
import subprocess
import sys
import tempfile
from time import monotonic, sleep

from control.sysfs import ControlError, PCI_ROOT, device_at, number, read
from control.trial import lock
from firmware.parser.__main__ import read_rom
from .hardware import PROJECT, check_live, load_state, pass_h01, save_state, snapshot, versions

STAGES = {
    "A": ((), "Inventory and device permissions", 0),
    "B": (("A",), "Native HIP vector correctness", 65),
    "C": (("B",), "rocBLAS and hipBLAS SGEMM", 0),
    "D": (("C",), "BDF-bound PyTorch operators", 75),
    "E": (("A",), "BDF-bound Vulkan compute", 100),
    "F": (("D", "E"), "LLM model offload", None),
    "G": (("D",), "Image model correctness", None),
    "H": (("G",), "Video model correctness", None),
    "I": (("B", "D", "E"), "Sustained thermal and numerical stability", None),
    "J": (("I",), "Runtime tuning and independent readback", None),
    "K": (("I",), "Multi-GPU correctness and topology", None),
    "L": (("I", "J"), "Separately authorized firmware evaluation", None),
}


def plan(passed):
    return [{"stage": key, "task": task, "requires": list(deps), "timeout_seconds": timeout,
             "status": "PASS" if key in passed else "BLOCKED" if timeout is None or any(
                 item not in passed for item in deps) else "NOT_RUN"}
            for key, (deps, task, timeout) in STAGES.items()]


def host_identity():
    dmi = Path("/sys/class/dmi/id")
    cpu = read(Path("/proc/cpuinfo")) or ""
    memory = read(Path("/proc/meminfo")) or ""
    return {"dmi": {name: read(dmi / name) for name in ("board_vendor", "board_name", "board_version",
                                                        "bios_vendor", "bios_version", "bios_date")},
            "cpu_model": next((line.partition(":")[2].strip() for line in cpu.splitlines()
                               if line.startswith("model name")), None),
            "installed_memory": next((line.partition(":")[2].strip() for line in memory.splitlines()
                                      if line.startswith("MemTotal:")), None),
            "versions": versions(),
            "kfd_read_write": os.access("/dev/kfd", os.R_OK | os.W_OK)}


def capture_inventory(device):
    result = snapshot(device)
    render = [Path("/dev/dri") / entry.name for entry in sorted((device.path / "drm").glob("renderD*"))]
    roots = device.path.resolve().parents
    result.update(render=[{"path": str(node), "read_write": os.access(node, os.R_OK | os.W_OK)} for node in render],
                  upstream_pci=[p.name for p in roots if (p / "vendor").is_file()],
                  physical_root=next((p.name for p in roots if re.fullmatch(r"pci[0-9a-f]{4}:[0-9a-f]{2}", p.name)), None))
    return result


def prerequisites(device, args):
    if os.geteuid() == 0 or not args.attended or not args.baseline or not args.original:
        raise ControlError("an unprivileged attending operator, Stock baseline and original ROM are required")
    baseline = load_state(args.baseline)
    check_live(device, baseline)
    expected = baseline["completed"].get("VR-H02", {}).get("evidence", {}).get("firmware_sha256")
    if not expected or read_rom(args.original)[1]["sha256"] != expected:
        raise ControlError("independent SPI evidence is missing or differs from the original")
    if (not args.tach or not re.fullmatch(r"/sys/class/hwmon/hwmon\d+/fan\d+_input", str(args.tach))
            or args.min_rpm is None or args.min_rpm <= 0
            or args.max_temp is None or not 0 < args.max_temp <= 90000):
        raise ControlError("specify approved external tachometer, minimum RPM and temperature ceiling")
    if not pass_h01(capture_inventory(device)):
        raise ControlError("current PCI identity is not an initialized Stock MI25 candidate")
    return expected


def watch(device, args, fingerprint, required_sensors):
    if fingerprint != device.fingerprint():
        raise ControlError("device disappeared or its identity changed")
    current = device.temperatures()
    fan = number(read(args.tach))
    power = device.power()
    if ("temp1_input" not in current or required_sensors - current.keys()
            or any(not 0 < value < args.max_temp for value in current.values())
            or fan is None or fan < args.min_rpm or power is None):
        raise ControlError("temperature, power or external cooling telemetry missing or outside the envelope")
    return {"monotonic": monotonic(), "temperature_mC": current, "rpm": fan, "power": power}


def probe(command, timeout, observe):
    env = {k: v for k, v in os.environ.items() if not k.startswith("HSA_OVERRIDE_GFX_VERSION")}
    trace = [observe()]
    failure = None
    with tempfile.TemporaryFile() as stdout, tempfile.TemporaryFile() as stderr:
        with subprocess.Popen(command, cwd=PROJECT, env=env, stdout=stdout, stderr=stderr,
                              start_new_session=True) as child:
            start = monotonic()
            try:
                while child.poll() is None:
                    if monotonic() - start >= timeout:
                        raise ControlError("probe timed out")
                    if os.fstat(stdout.fileno()).st_size + os.fstat(stderr.fileno()).st_size > 256 * 1024:
                        raise ControlError("probe exceeded the output budget")
                    trace.append(observe())
                    sleep(0.25)
            except BaseException as exc:
                try:
                    os.killpg(child.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
                if not isinstance(exc, ControlError):
                    raise
                failure = str(exc)
        stdout.seek(0)
        stderr.seek(0)
        try:
            result = json.loads(stdout.read(32768))
        except ValueError:
            result = None
        if failure is None:
            try:
                trace.append(observe())
            except ControlError as exc:
                failure = str(exc)
        return {"exit_code": child.returncode, "result": result, "samples": trace,
                "monitor_failure": failure,
                "stderr": stderr.read(8192).decode(errors="replace")}


def validate_result(stage, row, bdf):
    if row["exit_code"] or row.get("monitor_failure") or not isinstance(row["result"], dict):
        return False
    result = row["result"]
    if stage == "B":
        observed = result.get("numerical_record", {})
        return (result.get("status") == "NUMERICAL_PASS" and result.get("bdf") == observed.get("bdf") == bdf
                and observed.get("architecture") == "gfx900" and observed.get("checked_elements") == 1048576)
    if stage == "D":
        checks = result.get("checks")
        required = {"fp32_matmul": 4, "float32_causal_attention": 40, "float16_causal_attention": 40,
                    "float32_causal_conv3d": 240, "float16_causal_conv3d": 240}
        return (result.get("status") == "PASS" and result.get("scope") == "gfx900_torch_eager"
                and result.get("gpu_execution") == "PASS" and result.get("pci") == bdf
                and isinstance(checks, dict) and set(checks) == set(required)
                and all(isinstance(checks[name], dict) and checks[name].get("status") == "PASS"
                        and checks[name].get("elements") == count for name, count in required.items()))
    return (result.get("status") == "PASS" and result.get("backend") == "vulkan-amd-explicit-pci"
            and result.get("bdf") == bdf and result.get("checked_elements") == 64)


def execute(device, args, state):
    stage = args.stage
    past = state["passed"]
    deps, _, timeout = STAGES[stage]
    if timeout is None or any(dependency not in past for dependency in deps):
        return {"status": "BLOCKED", "reason": "stage requires prior evidence or a separately admitted workflow"}
    bdf = device.path.name
    if stage == "A":
        report = capture_inventory(device)
        host = host_identity()
        usable = pass_h01(report) and host["kfd_read_write"] and any(r["read_write"] for r in report["render"])
        return {"status": "PASS" if usable else "BLOCKED", "pci": report, "host": host}
    spi = prerequisites(device, args)
    if any(key != "A" and past[key].get("operator_bound_spi_sha256") != spi for key in deps):
        raise ControlError("prerequisite evidence belongs to a different SPI baseline")
    if stage == "C":
        prior = past["B"]
        row = prior["result"]["numerical_record"]
        passed = (prior.get("operator_bound_spi_sha256") == spi
                  and row.get("rocblas_sgemm") == "PASS" and row.get("hipblas_sgemm") == "PASS")
        return {"status": "PASS" if passed else "BLOCKED", "evidence_stage": "B",
                "operator_bound_spi_sha256": spi,
                "comparison": {name: row.get(name) for name in ("rocblas_sgemm", "hipblas_sgemm")}}
    if stage in ("B", "D") and (args.hip_index is None or args.hip_index < 0):
        raise ControlError("an explicit nonnegative HIP index is required")
    if stage == "B" and args.hip_lab:
        command = [sys.executable, "-m", "rocm.lab", "validate-device", args.hip_lab,
                   "--hip-index", str(args.hip_index), "--pci", bdf]
    elif stage == "D" and args.torch_lab:
        command = [sys.executable, "-m", "rocm.torch_lab", "verify", args.torch_lab,
                   "--hip-index", str(args.hip_index), "--pci", bdf]
    elif stage == "E":
        command = [PROJECT / "kernels/run-vulkan-probe.sh", bdf]
    else:
        raise ControlError("stage needs the corresponding pinned lab directory")
    required_sensors = set(device.temperatures())
    row = probe(command, timeout, lambda: watch(device, args, state["fingerprint"], required_sensors))
    status = "PASS" if validate_result(stage, row, bdf) else "BLOCKED" if row["exit_code"] == 2 else "FAIL"
    return {**row, "status": status, "command": list(map(str, command)),
            "operator_bound_spi_sha256": spi, "live_rom_hash_status": "NOT_RUN"}


def binding_state(path, device):
    state = load_qualification(path)
    binding = {"bdf": device.path.name, "fingerprint": device.fingerprint()}
    if state["binding"] and (state["binding"] != binding or state["kernel"] != os.uname().release):
        raise ControlError("qualification belongs to another card, BDF or kernel")
    return {**state, "binding": binding, "fingerprint": binding["fingerprint"], "kernel": os.uname().release}


def load_qualification(path):
    from control.admission import bounded_bytes, regular_file, strict_json

    try:
        with regular_file(path) as source:
            state = strict_json(bounded_bytes(source, 8 * 1024**2))
    except FileNotFoundError:
        return {"schema": 1, "binding": None, "passed": {}, "attempts": []}
    passed = state.get("passed")
    if (state["schema"] != 1 or not isinstance(passed, dict) or not isinstance(state["attempts"], list)
            or any(k not in STAGES or value.get("status") != "PASS" for k, value in passed.items())):
        raise ControlError("invalid qualification state")
    return state


def update_passes(passed, stage, report):
    # Any rerun can change the lab, measurements, or pass scope.
    invalid = {stage}
    for key, (deps, _, _) in STAGES.items():
        if invalid.intersection(deps):
            invalid.add(key)
    for key in invalid:
        passed.pop(key, None)
    if report["status"] == "PASS":
        passed[stage] = report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    commands.add_parser("discover")
    commands.add_parser("plan")
    run = commands.add_parser("run")
    run.add_argument("stage", choices=STAGES)
    run.add_argument("bdf")
    run.add_argument("report", type=Path)
    for name in ("baseline", "original", "tach", "hip-lab", "torch-lab"):
        run.add_argument(f"--{name}", type=Path)
    for name in ("hip-index", "min-rpm", "max-temp"):
        run.add_argument(f"--{name}", type=int)
    run.add_argument("--attended", action="store_true")
    args = parser.parse_args()
    try:
        if args.action != "run":
            report = {"stages": plan({})}
            if args.action == "discover":
                report["host"] = host_identity()
                from control.sysfs import inventory
                report["devices"] = inventory()["devices"]
        else:
            device = device_at(PCI_ROOT, args.bdf)
            with lock(args.report.with_name(args.report.name + ".lock")):
                state = binding_state(args.report, device)
                try:
                    report = execute(device, args, state)
                except (OSError, ValueError, ControlError) as exc:
                    report = {"status": "BLOCKED", "reason": str(exc)}
                report.update(stage=args.stage, recorded_at=datetime.now(timezone.utc).isoformat())
                update_passes(state["passed"], args.stage, report)
                state["attempts"].append(report)
                save_state(args.report, state)
        print(json.dumps(report, indent=2))
        return {"FAIL": 1, "BLOCKED": 2}.get(report.get("status"), 0)
    except (KeyError, AttributeError, ValueError, OSError, ControlError) as exc:
        parser.exit(2, f"Qualification: {exc}\n")


if __name__ == "__main__":
    raise SystemExit(main())
