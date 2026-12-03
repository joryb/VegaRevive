"""Guarded power-cap trials. A journal survives process or driver failures."""

from contextlib import contextmanager
import fcntl
import json
import os
from pathlib import Path
import platform
import signal
import stat
import subprocess
import tempfile
import time

from .admission import (
    DIGEST, STATE, admitted_workload, bounded_bytes, canonical_live_device,
    live_vbios_digest, load_power_admission, protected_directory, protected_file, regular_file, strict_json,
)
from .sysfs import BDF, ControlError, SENSOR, number, read, whole_watt_cap

PROJECT = Path(__file__).resolve().parents[1]
MAX_SECONDS = 180
VALIDATED_WORKLOAD = PROJECT / "hip/run-smoke.sh"


@contextmanager
def lock(directory):
    directory.mkdir(mode=0o700, parents=True, exist_ok=True)
    directory_stat = directory.lstat()
    if (not stat.S_ISDIR(directory_stat.st_mode) or directory_stat.st_uid != os.geteuid() or
            directory_stat.st_mode & 0o077):
        raise ControlError("trial state directory must be owned by the caller with private permissions")
    fd = os.open(directory / "lock", os.O_RDWR | os.O_CREAT | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, "w") as handle:
        try:
            fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as exc:
            raise ControlError("another tuning transaction holds this state lock") from exc
        yield


def record(directory, name, value):
    temp = None
    try:
        with tempfile.NamedTemporaryFile(mode="w", dir=directory, delete=False) as handle:
            temp = Path(handle.name)
            json.dump(value, handle, indent=2, allow_nan=False)
            handle.write("\n")
            handle.flush()
            os.fsync(handle.fileno())
        temp.replace(directory / name)
        sync_directory(directory)
    finally:
        if temp is not None:
            temp.unlink(missing_ok=True)


def sync_directory(directory):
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
    if not whole_watt_cap(cap) or not whole_watt_cap(current):
        raise ControlError("trial and original caps must be representable as whole watts")
    if (minimum is None or maximum is None or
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


def valid_journal(journal):
    if not isinstance(journal, dict) or not (
        isinstance(journal.get("bdf"), str) and BDF.fullmatch(journal["bdf"]) and
        isinstance(journal.get("fingerprint"), str) and DIGEST.fullmatch(journal["fingerprint"]) and
        isinstance(journal.get("hwmon"), str) and Path(journal["hwmon"]).is_absolute() and
        all(whole_watt_cap(journal.get(key)) for key in ("original_uW", "requested_uW")) and
        type(journal.get("time_ns")) is int and 0 < journal["time_ns"] < 2**64 and
        journal["requested_uW"] < journal["original_uW"]
    ):
        raise ControlError("invalid recovery journal; leaving it intact")


def restore_pending(device, directory, journal, writer=None):
    valid_journal(journal)
    if (device.fingerprint() != journal["fingerprint"] or
            device.evidence()["bdf"] != journal["bdf"] or
            str(device.monitor().resolve()) != journal["hwmon"]):
        raise ControlError("device or hwmon identity changed; original cap must be recovered manually")
    current = device.cap()
    if current not in (journal["original_uW"], journal["requested_uW"]):
        raise ControlError("unexpected cap drift; refusing to overwrite an unknown external setting")
    if current != journal["original_uW"]:
        if writer is None:
            device.write_cap(journal["original_uW"])
        else:
            writer(journal["original_uW"], current)
    if device.cap() != journal["original_uW"]:
        raise ControlError("original cap did not read back after restore")
    (directory / "pending.json").unlink()
    sync_directory(directory)


def recover(device, directory):
    reject_live(device)
    with lock(directory):
        with regular_file(directory / "pending.json") as handle:
            journal = strict_json(bounded_bytes(handle))
        restore_pending(device, directory, journal)
        return {"status": "PASS", "restored_uW": journal["original_uW"]}


def workload(device_index, device_bdf, timeout, observe, *, executable=VALIDATED_WORKLOAD, process_options=None):
    # The correctness workload verifies the PCI assignment before dispatching.
    argv = [str(executable), str(device_index), device_bdf]
    with tempfile.TemporaryFile() as output, tempfile.TemporaryFile() as error:
        with subprocess.Popen(argv, stdout=output, stderr=error, start_new_session=True,
                              **(process_options or {})) as process:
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
                result = strict_json(bounded_bytes(output, 8192))
            except ControlError as exc:
                raise ControlError("correctness workload output is invalid") from exc
            if (result.get("status") != "PASS" or
                    result.get("architecture") != "gfx900" or result.get("bdf") != device_bdf):
                raise ControlError("missing native gfx900 correctness evidence")
            return result


def reject_live(device):
    if device.path.resolve().is_relative_to("/sys"):
        raise ControlError("physical writes cannot use the synthetic trial path")


def run(device, directory, policy, requested_uW, device_index, seconds, runner=workload):
    reject_live(device)

    def writer(cap, expected):
        if device.cap() != expected:
            raise ControlError("power-cap state changed before write")
        device.write_cap(cap)

    return _run(device, directory, policy, requested_uW, device_index, seconds, runner, writer)


def _run(device, directory, policy, requested_uW, device_index, seconds, runner, writer, admitted=None):
    if type(seconds) is not int or not 1 <= seconds <= MAX_SECONDS:
        raise ControlError(f"timeout must be between 1 and {MAX_SECONDS} seconds")
    if type(device_index) is not int or not 0 <= device_index < 2**31:
        raise ControlError("a nonnegative HIP device index is required")
    with lock(directory):
        pending = directory / "pending.json"
        if pending.exists() or pending.is_symlink():
            raise ControlError("a prior attempt has an outstanding recovery journal")
        original, watch = envelope(device, policy, requested_uW)
        fingerprint = device.fingerprint()
        bdf = device.evidence()["bdf"]
        measurements = {"baseline": sample(device, watch), "trial": []}
        journal = {"bdf": bdf, "fingerprint": fingerprint, "hwmon": str(device.monitor().resolve()),
                   "original_uW": original, "requested_uW": requested_uW, "time_ns": time.time_ns(),
                   "hardware": "physical" if admitted else "synthetic", "certification_status": "NOT_RUN"}
        if admitted:
            journal["administrator_record"] = admitted.evidence()
        record(directory, pending.name, journal)
        result = {**journal, "status": "FAIL", "measurements": measurements, "restored": False,
                  "readback_status": "NOT_RUN", "power_enforcement_status": "NOT_RUN"}

        def observe():
            measurements["trial"].append(sample(device, watch, fingerprint, requested_uW))

        try:
            writer(requested_uW, original)
            observe()
            result["readback_status"] = "PASS"
            result["workload"] = runner(device_index, bdf, seconds, observe)
            observe()
            result["status"] = "PASS"
        except (ControlError, OSError, KeyboardInterrupt) as exc:
            result["error"] = str(exc) or "interrupted"
        finally:
            try:
                restore_pending(device, directory, journal, writer)
                result["restored"] = True
            except (ControlError, OSError) as exc:
                result.update(status="FAIL", restore_error=str(exc))
            record(directory, f"trial-{journal['time_ns']}.json", result)
        return result


def _write_live_cap(device, microwatts, expected, check_identity):
    """Keep the opened sysfs inode stable across the final identity check."""
    check_identity()
    path = device.cap_path()
    if not path.resolve().is_relative_to(device.path.resolve()):
        raise ControlError("power cap is outside the admitted PCI device")
    fd = os.open(path, os.O_RDWR | os.O_NOFOLLOW)
    try:
        check_identity()
        opened = os.fstat(fd)
        current = (device.cap_path()).stat(follow_symlinks=False)
        if not os.path.samestat(opened, current):
            raise ControlError("power cap node changed during setup")
        if number(os.pread(fd, 64, 0).decode("ascii").strip()) != expected:
            raise ControlError("power-cap state changed before write")
        raw = f"{microwatts}\n".encode("ascii")
        if os.write(fd, raw) != len(raw):
            raise ControlError("short write to power cap")
    finally:
        os.close(fd)


def run_hardware(device, envelope_path, requested_uW, device_index, seconds):
    policy, admission = load_power_admission(device, envelope_path)
    directory = STATE / admission.bdf
    with protected_directory(directory, create=True), admitted_workload(admission) as (executable, options):
        def writer(cap, expected):
            _write_live_cap(device, cap, expected, lambda: admission.check_identity(device))

        def runner(index, bdf, timeout, observe):
            return workload(index, bdf, timeout, observe, executable=executable, process_options=options)

        return _run(device, directory, policy, requested_uW, device_index, seconds, runner, writer, admission)


def recover_hardware(device):
    if os.geteuid() != 0 or not canonical_live_device(device):
        raise ControlError("hardware recovery requires a local administrator and a real PCI sysfs device")
    directory = STATE / device.path.name
    with protected_directory(directory), lock(directory):
        with protected_file(directory / "pending.json") as handle:
            journal = strict_json(bounded_bytes(handle))
        valid_journal(journal)
        saved = journal.get("administrator_record")
        if (journal.get("hardware") != "physical" or not isinstance(saved, dict) or
                saved.get("bdf") != journal["bdf"] or saved.get("fingerprint") != journal["fingerprint"]):
            raise ControlError("pending state was not recorded by an admitted physical trial")

        def check_identity():
            if (device.fingerprint() != saved["fingerprint"] or
                    live_vbios_digest(device) != saved.get("runtime_vbios_sha256") or
                    platform.release() != saved.get("kernel_release")):
                raise ControlError("live device, kernel or VBIOS differs from recovery journal")

        check_identity()
        restore_pending(device, directory, journal,
                        lambda cap, expected: _write_live_cap(device, cap, expected, check_identity))
        return {"status": "PASS", "restored_uW": journal["original_uW"], "hardware": "physical"}
