"""Guarded power-cap trials. A journal survives process or driver failures."""

from contextlib import contextmanager
import fcntl
import json
import os
from pathlib import Path
import signal
import subprocess
import tempfile
import time

from .sysfs import ControlError, SENSOR, number, read

PROJECT = Path(__file__).resolve().parents[1]
MAX_SECONDS = 180
VALIDATED_WORKLOAD = PROJECT / "hip/run-smoke.sh"


@contextmanager
def lock(directory):
    directory.mkdir(mode=0o700, parents=True, exist_ok=True)
    directory_stat = directory.stat()
    if directory_stat.st_uid != os.geteuid() or directory_stat.st_mode & 0o077:
        raise ControlError("trial state directory must be owned by the caller with private permissions")
    fd = os.open(directory / "lock", os.O_RDWR | os.O_CREAT | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, "w") as handle:
        try:
            fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as exc:
            raise ControlError("another tuning transaction holds this state lock") from exc
        yield


def record(directory, name, value):
    with tempfile.NamedTemporaryFile(mode="w", dir=directory, delete=False) as handle:
        temp = Path(handle.name)
        json.dump(value, handle, indent=2, allow_nan=False)
        handle.write("\n")
        handle.flush()
        os.fsync(handle.fileno())
    temp.replace(directory / name)
    fd = os.open(directory, os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def envelope(device, policy, cap):
    if not isinstance(policy, dict) or policy.get("validation_status") != "VERIFIED":
        raise ControlError("a reviewed, verified per-device operating envelope is required")
    if (policy.get("fingerprint") != device.fingerprint() or
            policy.get("bdf") != device.evidence()["bdf"]):
        raise ControlError("policy does not match the selected physical-card fingerprint and BDF")
    limits = (policy.get("min_cap_uW"), policy.get("max_cap_uW"))
    if any(type(v) is not int or v <= 0 for v in limits) or not isinstance(policy.get("evidence"), str) or not policy["evidence"].strip():
        raise ControlError("policy must contain evidence and positive integer cap bounds")
    watch = policy.get("max_temps_mC")
    if (not isinstance(watch, dict) or not watch or any(
        not SENSOR.fullmatch(key) or not key.startswith("temp") or not key.endswith("_input")
        or type(limit) is not int or not 0 < limit <= 90000 for key, limit in watch.items()
    )):
        raise ControlError("expected explicit sensor limits in millidegrees C, at most 90000")
    directory = device.monitor()
    minimum = number(read(directory / "power1_cap_min"))
    maximum = number(read(directory / "power1_cap_max"))
    current = device.cap()
    if (minimum is None or maximum is None or type(cap) is not int or
            not max(minimum, limits[0]) <= cap < current <= min(maximum, limits[1])):
        raise ControlError("request must reduce the observed cap within both driver and reviewed bounds")
    return current, watch


def sample(device, watch, fingerprint=None, expected_cap=None):
    if fingerprint is not None and (device.fingerprint() != fingerprint or device.cap() != expected_cap):
        raise ControlError("device identity or power cap changed during the trial")
    values = device.temperatures()
    for name, limit in watch.items():
        if name not in values or values[name] >= limit or values[name] <= 0:
            raise ControlError(f"required thermal sensor missing or over limit: {name}")
    power = device.power()
    if power is None:
        raise ControlError("device power telemetry missing")
    return {"seconds_monotonic": time.monotonic(), "temperature_mC": values, "reported_power": power}


def restore_pending(device, directory, journal):
    if (device.fingerprint() != journal["fingerprint"] or
            device.evidence()["bdf"] != journal["bdf"] or
            str(device.monitor().resolve()) != journal["hwmon"]):
        raise ControlError("device or hwmon identity changed; original cap must be recovered manually")
    current = device.cap()
    if current not in (journal["original_uW"], journal["requested_uW"]):
        raise ControlError("unexpected cap drift; refusing to overwrite an unknown external setting")
    if current != journal["original_uW"]:
        device.write_cap(journal["original_uW"])
    if device.cap() != journal["original_uW"]:
        raise ControlError("original cap did not read back after restore")
    (directory / "pending.json").unlink()


def recover(device, directory):
    with lock(directory):
        journal = json.loads((directory / "pending.json").read_text())
        restore_pending(device, directory, journal)
        return {"status": "PASS", "restored_uW": journal["original_uW"]}


def workload(device_index, device_bdf, timeout, observe):
    # hip/run-smoke verifies the explicit PCI assignment before dispatching.
    argv = [str(VALIDATED_WORKLOAD), str(device_index), device_bdf]
    with tempfile.TemporaryFile() as output, tempfile.TemporaryFile() as error:
        with subprocess.Popen(argv, stdout=output, stderr=error, start_new_session=True) as process:
            start = time.monotonic()
            try:
                while process.poll() is None:
                    observe()
                    if time.monotonic() - start > timeout:
                        raise ControlError("correctness workload timed out")
                    time.sleep(0.25)
            finally:
                if process.poll() is None:
                    try:
                        os.killpg(process.pid, signal.SIGKILL)
                    except ProcessLookupError:
                        pass
                    process.wait()
            output.seek(0)
            error.seek(0)
            if process.returncode:
                raise ControlError(f"correctness workload exit {process.returncode}: {error.read(1000).decode(errors='replace')}")
            try:
                result = json.loads(output.read(8192))
            except ValueError as exc:
                raise ControlError("correctness workload output is invalid") from exc
            if (not isinstance(result, dict) or result.get("status") != "PASS" or
                    result.get("architecture") != "gfx900" or result.get("bdf") != device_bdf):
                raise ControlError("missing native gfx900 correctness evidence")
            return result


def run(device, directory, policy, requested_uW, device_index, seconds, runner=workload):
    if type(seconds) is not int or not 1 <= seconds <= MAX_SECONDS:
        raise ControlError(f"timeout must be between 1 and {MAX_SECONDS} seconds")
    with lock(directory):
        pending = directory / "pending.json"
        if pending.exists():
            raise ControlError("a prior attempt has an outstanding recovery journal")
        original, watch = envelope(device, policy, requested_uW)
        fingerprint = device.fingerprint()
        bdf = device.evidence()["bdf"]
        measurements = {"baseline": sample(device, watch), "trial": []}
        journal = {"bdf": bdf, "fingerprint": fingerprint, "hwmon": str(device.monitor().resolve()),
                   "original_uW": original, "requested_uW": requested_uW, "time_ns": time.time_ns()}
        record(directory, pending.name, journal)
        result = {**journal, "status": "FAIL", "measurements": measurements, "restored": False,
                  "readback_status": "NOT_RUN", "power_enforcement_status": "NOT_RUN"}

        def observe():
            measurements["trial"].append(sample(device, watch, fingerprint, requested_uW))

        try:
            device.write_cap(requested_uW)
            observe()
            result["readback_status"] = "PASS"
            result["workload"] = runner(device_index, bdf, seconds, observe)
            observe()
            result["status"] = "PASS"
        except (ControlError, OSError, KeyboardInterrupt) as exc:
            result["error"] = str(exc) or "interrupted"
        finally:
            try:
                restore_pending(device, directory, journal)
                result["restored"] = True
            except (ControlError, OSError) as exc:
                result.update(status="FAIL", restore_error=str(exc))
            record(directory, f"trial-{journal['time_ns']}.json", result)
        return result
