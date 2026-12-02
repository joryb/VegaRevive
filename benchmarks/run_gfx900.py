"""Repeat native HIP correctness on one stock card and retain observed telemetry."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import time

from control.sysfs import ControlError, PCI_ROOT, device_at
from control.trial import PROJECT


def run(bdf, device_index, rom, repeats):
    result = {"hardware": "physical", "status": "BLOCKED", "bdf": bdf,
              "runs": [], "execution_scope": "native HIP correctness and host elapsed time"}
    if device_index < 0 or not 1 <= repeats <= 10:
        raise ValueError("select a nonnegative HIP index and 1–10 recorded runs")
    hipcc = shutil.which("hipcc")
    if not hipcc:
        return {**result, "reason": "hipcc unavailable"}
    try:
        device = device_at(PCI_ROOT, bdf)
        result.update(fingerprint=device.fingerprint(), identity=device.evidence(),
                      operator_supplied_rom_sha256=sha256(rom.read_bytes()).hexdigest())
    except (ControlError, OSError) as exc:
        return {**result, "reason": str(exc)}
    with tempfile.TemporaryDirectory() as tmp:
        executable = Path(tmp) / "smoke"
        src = PROJECT / "hip/gfx900_smoke.cpp"
        result["source_sha256"] = sha256(src.read_bytes()).hexdigest()
        try:
            build = subprocess.run([hipcc, "-O2", "-std=c++17", "--offload-arch=gfx900",
                                    str(src), "-o", str(executable)],
                                   capture_output=True, text=True, timeout=180)
            if build.returncode:
                return {**result, "status": "FAIL", "build_error": build.stderr[-4000:]}
            result["binary_sha256"] = sha256(executable.read_bytes()).hexdigest()
            for index in range(-1, repeats):
                before = device.snapshot()
                if before["fingerprint"] != result["fingerprint"]:
                    return {**result, "status": "FAIL", "reason": "device identity changed"}
                start = time.monotonic()
                process = subprocess.run([str(executable), str(device_index), bdf], capture_output=True,
                                         text=True, timeout=60)
                row = {"warmup": index < 0, "host_elapsed_s": time.monotonic() - start,
                       "returncode": process.returncode, "before": before,
                       "after": device.snapshot(), "stderr": process.stderr[-4000:]}
                result["runs"].append(row)
                try:
                    row["correctness"] = json.loads(process.stdout)
                except ValueError:
                    return {**result, "status": "FAIL", "unexpected_output": process.stdout[-4000:]}
                if (process.returncode or row["correctness"].get("status") != "PASS" or
                        row["correctness"].get("bdf") != bdf or
                        row["after"]["fingerprint"] != result["fingerprint"]):
                    return {**result, "status": "FAIL", "reason": "runtime correctness or device check failed"}
        except (OSError, subprocess.TimeoutExpired) as exc:
            return {**result, "status": "FAIL", "reason": str(exc)}
    return {**result, "status": "PASS", "stability_certification": "NOT_RUN"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("bdf")
    parser.add_argument("hip_index", type=int)
    parser.add_argument("physical_rom", type=Path)
    parser.add_argument("--repeats", type=int, default=3)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    try:
        result = run(args.bdf, args.hip_index, args.physical_rom, args.repeats)
        content = json.dumps(result, indent=2) + "\n"
        if args.output:
            with args.output.open("x") as handle:
                handle.write(content)
        print(content, end="")
    except (ValueError, OSError) as exc:
        parser.exit(2, f"Benchmark input error: {exc}\n")
    raise SystemExit({"PASS": 0, "FAIL": 1, "BLOCKED": 2}[result["status"]])


if __name__ == "__main__":
    main()
