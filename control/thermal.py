"""Read-only thermal observations and bounded attended workload supervision.

This module never changes clocks, fans, power limits or firmware. An operator
supplies a separately reviewed per-board monitoring policy; its JSON labels do
not grant runtime-control authority or hardware certification.
"""

from collections import deque
from dataclasses import dataclass
from hashlib import sha256
import gzip
import json
import os
from pathlib import Path
import re
import signal
import stat
import subprocess
import sys
import tempfile
import time

from .stability import finite
from .sysfs import ControlError, number, read
from .workloads import terminate

MAX_OUTPUT = 256 * 1024
MAX_TELEMETRY = 64 * 1024**2


@dataclass(frozen=True)
class ThermalPolicy:
    board: str
    fingerprint: str
    temperatures_mC: dict
    power_max_uW: int
    minimum_rpm: int
    maximum_age_s: float
    evidence: str

    @classmethod
    def from_document(cls, item, board, fingerprint):
        if not isinstance(item, dict) or item.get("board") != board or item.get("fingerprint") != fingerprint:
            raise ControlError("monitoring policy is bound to a different board or device")
        temperatures = item.get("temperatures_mC")
        if (not isinstance(temperatures, dict) or "temp1_input" not in temperatures or
                any(not re.fullmatch(r"temp[0-9]{1,2}_input", name) or type(limit) is not int or
                    not 0 < limit <= 90000 for name, limit in temperatures.items())):
            raise ControlError("explicit board-reviewed temperature ceilings, including edge, are required")
        power, rpm, age = (item.get(k) for k in ("power_max_uW", "minimum_rpm", "maximum_age_s"))
        if (type(power) is not int or power <= 0 or type(rpm) is not int or rpm <= 0 or
                not finite(age) or not 0 < age <= 5 or not isinstance(item.get("evidence"), str) or
                not item["evidence"].strip()):
            raise ControlError("reviewed power, airflow, freshness and policy evidence are required")
        return cls(board, fingerprint, temperatures.copy(), power, rpm, age, item["evidence"])

    def check(self, sample, now):
        if not isinstance(sample, dict) or not finite(now):
            raise ControlError("invalid telemetry sample or clock")
        if sample.get("fingerprint") != self.fingerprint:
            raise ControlError("device disappeared or its identity changed")
        stamp = sample.get("monotonic")
        if not finite(stamp) or not 0 <= stamp <= now <= stamp + self.maximum_age_s:
            raise ControlError("telemetry is stale or has an invalid timestamp")
        started = sample.get("acquisition_started", stamp)
        if not finite(started) or not 0 <= started <= stamp or stamp - started > self.maximum_age_s:
            raise ControlError("telemetry acquisition exceeded its freshness bound")
        temperatures = sample.get("temperatures_mC")
        if not isinstance(temperatures, dict):
            raise ControlError("required temperature telemetry is missing")
        if set(temperatures) - self.temperatures_mC.keys():
            raise ControlError("an exposed sensor has no reviewed thermal ceiling")
        for name, ceiling in self.temperatures_mC.items():
            value = temperatures.get(name)
            if type(value) is not int or not 0 < value < ceiling:
                raise ControlError(f"required sensor missing, invalid or at ceiling: {name}")
        power, rpm = sample.get("power_uW"), sample.get("rpm")
        if type(power) is not int or power <= 0:
            raise ControlError("power telemetry missing or invalid")
        if power > self.power_max_uW:
            raise ControlError(f"power {power} uW over reviewed monitoring ceiling {self.power_max_uW} uW")
        if type(rpm) is not int or rpm < self.minimum_rpm:
            raise ControlError("external cooling feedback missing or below reviewed minimum")
        if sample.get("driver_faults") != [] or sample.get("fault_monitor") != "PASS":
            raise ControlError("driver fault observed or kernel fault monitoring unavailable")
        return sample


class KernelFaultMonitor:
    """Consume the current boot's kernel journal by cursor, without sudo."""
    def __init__(self, bdf, execute=subprocess.run):
        self.bdf, self.execute, self.cursor = bdf, execute, None

    def sample(self):
        command = ["journalctl", "--kernel", "--no-pager", "--show-cursor", "--output=json", "-n", "256"]
        command += ["--after-cursor", self.cursor] if self.cursor else ["-n", "1"]
        with tempfile.TemporaryFile() as out, tempfile.TemporaryFile() as err:
            result = self.execute(command, stdout=out, stderr=err, timeout=4, check=False)
            if result.returncode or os.fstat(out.fileno()).st_size > MAX_OUTPUT:
                raise ControlError("readable bounded kernel journal required for fault monitoring")
            err.seek(0)
            if err.read(4096).strip():
                raise ControlError("kernel journal access is partial or emitted a diagnostic")
            out.seek(0)
            lines = out.read(MAX_OUTPUT).decode(errors="replace").splitlines()
        cursor = next((line.removeprefix("-- cursor: ").strip() for line in lines if line.startswith("-- cursor: ")), None)
        if not cursor:
            if self.cursor and not any(line.startswith("{") for line in lines):
                return []
            raise ControlError("kernel journal did not provide a resumable cursor")
        messages = []
        if sum(line.startswith("{") for line in lines) >= 256:
            raise ControlError("kernel journal volume exceeded the complete fault-observation window")
        for line in lines:
            if not line.startswith("{"):
                continue
            row = json.loads(line)
            message = str(row.get("MESSAGE", ""))
            if re.search(r"amdgpu|\bdrm\b|" + re.escape(self.bdf), message, re.I) and re.search(
                    r"fault|timeout|timed out|reset|fatal|uncorrectable|device lost|GPU recovery", message, re.I):
                messages.append(message[:2048])
        self.cursor = cursor
        return messages


class SysfsSampler:
    def __init__(self, device, tach, fault_monitor):
        self.device, self.tach, self.fault_monitor = device, Path(tach), fault_monitor
        self.previous_counters = {}
        if not re.fullmatch(r"/sys/class/hwmon/hwmon[0-9]+/fan[0-9]+_input", str(self.tach)):
            raise ControlError("an independently identified external hwmon tachometer is required")
        self.tach_identity = self._tach_identity()

    def _tach_identity(self):
        monitor = self.tach.parent
        chip = read(monitor / "name")
        device = monitor / "device"
        if not chip or chip in {"amdgpu", "nouveau", "radeon"} or (read(device / "class") or "").startswith("0x03"):
            raise ControlError("external cooling requires a non-GPU tachometer with an identified controller")
        return chip, self.tach.resolve(strict=True)

    def __call__(self):
        started = time.monotonic()
        observed = self.device.snapshot()
        from .access import accessible
        if not accessible(observed,hip=True):raise ControlError("selected device render/KFD binding or permissions became unavailable")
        fingerprint = self.device.fingerprint()
        power = self.device.power()
        temperatures = self.device.temperatures()
        if self._tach_identity() != self.tach_identity:
            raise ControlError("external tachometer controller changed")
        # Read the pinned path even if hwmon numbering changes after the check.
        rpm = number(read(self.tach_identity[1]))
        faults = self.fault_monitor.sample()
        counters={}
        # Driver-exposed RAS/AER counters are optional observations. When
        # exposed, malformed data, counter resets or increases abort the load.
        for name in ('ras/umc_err_count','aer_dev_correctable','aer_dev_nonfatal','aer_dev_fatal'):
            node=self.device.path/name
            if node.exists():
                raw=read(node)
                pairs=re.findall(r'^([^:\n]+):?\s+([0-9]+)\s*$',raw or '',re.M)
                if not pairs:raise ControlError('unreadable/malformed error counter: '+name)
                for key,value in pairs:
                    label=name+'/'+key.strip();counters[label]=int(value)
                    if label in self.previous_counters and counters[label]!=self.previous_counters[label]:
                        faults.append('hardware error counter changed: '+label)
        if set(self.previous_counters)-set(counters):raise ControlError('previously exposed RAS/AER counter disappeared')
        self.previous_counters=counters.copy()
        return {"monotonic": time.monotonic(), "acquisition_started": started,
                "freshness_source": "read_completion_monotonic", "hardware_sensor_timestamp": "UNAVAILABLE",
                "fingerprint": fingerprint, "temperatures_mC": temperatures, "rpm": rpm,
                "tach_controller": self.tach_identity[0], "tach_path": str(self.tach_identity[1]),
                "sensor_labels": {f"{monitor}/{name}": value for monitor, fields in observed.get("hwmon", {}).items()
                                  for name, value in fields.items() if re.fullmatch(r"(?:temp|power|freq)[0-9]+_label", name)},
                "power_uW": power.get("value_uW") if isinstance(power, dict) else None,
                "power_source": power.get("node") if isinstance(power, dict) else None,
                "power_label": power.get("label") if isinstance(power, dict) else None,
                "telemetry": observed.get("telemetry", {}),
                "clock_sensor_Hz": {f"{monitor}/{name}": number(value) for monitor, fields in observed.get("hwmon", {}).items()
                                    for name, value in fields.items() if re.fullmatch(r"freq[0-9]+_input", name)},
                "throttling_cause": "UNKNOWN unless independently reported in captured driver events",
                "clock_states": {name: observed["interfaces"].get(name, {}).get("text")
                                 for name in ("pp_dpm_sclk", "pp_dpm_mclk", "pp_dpm_socclk")},
                "driver_faults": faults, "fault_monitor": "PASS", "ras_aer_counters":counters}



def cleanup(process):
    errors = []
    try:
        terminate(process)
    except (OSError, subprocess.TimeoutExpired) as exc:
        errors.append(str(exc))
    # A child can exit while descendants retain the session and resources.
    try:
        os.killpg(process.pid, signal.SIGKILL)
    except ProcessLookupError:
        pass
    except OSError as exc:
        errors.append(str(exc))
    try:
        process.wait(timeout=3)
    except (OSError, subprocess.TimeoutExpired) as exc:
        errors.append(str(exc))
    return {"status": "FAIL" if errors else "PASS", "errors": errors,
            "scope": "owned process/session termination; kernel recovery independently observed"}


def supervise(command, timeout, sampler, policy, directory, canceled=lambda: False, poll_s=0.25,
              output_limit=MAX_OUTPUT, memory_limit_bytes=None, workload_env=None):
    """Execute caller-constructed registered argv, with no shell or live tuning."""
    if (not isinstance(command, (tuple, list)) or not command or any(not isinstance(x, str) for x in command)
            or not finite(timeout) or not 0 < timeout <= 90000 or not finite(poll_s) or not 0 < poll_s <= 1
            or type(output_limit) is not int or not MAX_OUTPUT <= output_limit <= 4 * 1024**2):
        raise ControlError("bounded structured workload command required")
    if memory_limit_bytes is not None and (type(memory_limit_bytes) is not int or memory_limit_bytes<64*1024**2):
        raise ControlError('bounded positive workload RSS budget required')
    if directory.is_symlink() or not directory.is_dir():
        raise ControlError("existing private attempt directory required")
    metadata = directory.stat()
    if metadata.st_uid != os.geteuid() or metadata.st_mode & 0o077:
        raise ControlError("attempt directory requires private caller ownership")
    original = policy.check(sampler(), time.monotonic())
    samples = deque([original], maxlen=256)
    started, failure, status, process = time.monotonic(), None, "RUNNING", None
    source_env = os.environ if workload_env is None else workload_env
    env = {key: value for key, value in source_env.items()
           if not key.startswith("HSA_OVERRIDE_GFX_VERSION") and key not in
           {"CUDA_VISIBLE_DEVICES", "HIP_VISIBLE_DEVICES", "ROCR_VISIBLE_DEVICES"}}
    # A synthetic source is test-only and cannot grant hardware certification.
    with (directory / "stdout.json").open("xb") as out, (directory / "stderr.log").open("xb") as err, \
            gzip.open(directory / "telemetry.jsonl.gz", "xt", encoding="utf-8") as trace:
        heartbeat = directory / "monitor-heartbeat"
        last_logged = None
        rejected = None
        def observe():
            nonlocal last_logged, rejected
            sample = sampler()
            now = time.monotonic()
            try:
                sample = policy.check(sample, now)
            except ControlError as exc:
                rejected = {"rejection": str(exc), "sample": sample}
                raise
            # An independent lease expires even if the next sysfs read blocks
            # while the supervisor is still alive.
            with tempfile.NamedTemporaryFile(mode="w", dir=directory, delete=False) as lease:
                lease.write(str(now))
                pending_lease = Path(lease.name)
            pending_lease.replace(heartbeat)
            samples.append(sample)
            if last_logged is None or now - last_logged >= 1:
                trace.write(json.dumps(sample, allow_nan=False) + "\n")
                trace.flush()
                last_logged = now
            if (directory / "telemetry.jsonl.gz").stat().st_size > MAX_TELEMETRY:
                raise ControlError("telemetry log exceeded its storage budget")
        try:
            observe()
            if canceled():
                raise ControlError("canceled before workload start")
            guarded = [sys.executable, "-m", "control.thermal", "--worker", str(os.getpid()),
                       str(timeout), json.dumps(command), str(heartbeat), str(policy.maximum_age_s), str(memory_limit_bytes or 0)]
            process = subprocess.Popen(guarded, stdin=subprocess.DEVNULL, stdout=out, stderr=err,
                                       env=env, cwd=Path(__file__).resolve().parents[1], start_new_session=True)
            while process.poll() is None:
                if canceled():
                    status, failure = "CANCELED", "operator cancellation"
                    break
                if time.monotonic() - started >= timeout:
                    status, failure = "TIMEOUT", "workload timeout"
                    break
                if os.fstat(out.fileno()).st_size + os.fstat(err.fileno()).st_size > output_limit:
                    raise ControlError("workload output budget exceeded")
                observe()
                time.sleep(poll_s)
            if status == "RUNNING":
                observe()
                status = "PASS" if process.returncode == 0 else "BLOCKED" if process.returncode == 2 else "FAIL"
        except (OSError, ValueError, ControlError) as exc:
            status, failure = ("CANCELED" if canceled() else "FAIL"), str(exc)
        finally:
            result = cleanup(process) if process is not None else {"status": "PASS", "scope": "no child started", "errors": []}
            if result["status"] != "PASS":
                status, failure = "FAIL", "workload cleanup did not complete"
        # Preserve the trigger even between periodic log entries. Never renew
        # the lease for a rejected reading or delay cleanup to serialize it.
        if rejected is not None:
            try:
                line = json.dumps(rejected, allow_nan=False)
            except (ValueError, TypeError):
                line = json.dumps({"rejection": rejected["rejection"], "sample": None})
            trace.write(line + "\n")
    raw = (directory / "stdout.json").read_bytes()
    parsed = None
    if len(raw) <= MAX_OUTPUT:
        try:
            parsed = json.loads(raw)
        except (ValueError, UnicodeError):
            pass
    return {"status": status, "scope": "attended_process_supervision", "failure": failure,
            "exit_code": process.returncode if process else None, "command": command,
            "result": parsed, "cleanup": result, "recent_samples": list(samples),
            "seconds": time.monotonic() - started, "physical_certification": "NOT_RUN",
            "telemetry_file": "telemetry.jsonl.gz",
            "telemetry_sha256": sha256((directory / "telemetry.jsonl.gz").read_bytes()).hexdigest(),
            "stdout_sha256": sha256(raw).hexdigest()}


def process_group_rss(pgid):
    """Conservative resident-byte sum for this owned Linux process group."""
    total=0
    for entry in Path('/proc').iterdir():
        if not entry.name.isdecimal():continue
        try:
            fields=(entry/'stat').read_text().rsplit(')',1)[1].split()
            if int(fields[2])==pgid:total+=int(fields[21])*os.sysconf('SC_PAGE_SIZE')
        except (OSError,ValueError,IndexError):continue
    return total


def lease_is_fresh(heartbeat, maximum_age_s):
    try:
        seen = float(Path(heartbeat).read_text(encoding='ascii'))
        return finite(seen) and 0 <= time.monotonic() - seen <= maximum_age_s
    except (OSError, ValueError, TypeError):
        return False


def require_live_supervision():
    try:
        owner = int(os.environ['VEGAREVIVE_WATCHDOG_PID'])
        lease = os.environ['VEGAREVIVE_THERMAL_SUPERVISED']
        age = float(os.environ['VEGAREVIVE_THERMAL_MAX_AGE'])
    except (KeyError, ValueError) as error:
        raise ControlError('run this workload through attended validation.stock supervision') from error
    if os.getppid() != owner or not lease_is_fresh(lease, age):
        raise ControlError('live attended thermal watchdog lease required')


def worker(parent_pid, timeout, command, heartbeat=None, maximum_age_s=None, memory_limit_bytes=0):
    """Independent watchdog kills its owned session if the supervisor disappears."""
    if os.getpid() != os.getpgrp() or os.getppid() != parent_pid:
        return 2
    canceled = False
    def request_stop(signum, frame):
        nonlocal canceled
        canceled = True
    for signum in (signal.SIGTERM, signal.SIGINT):
        signal.signal(signum, request_stop)
    env = os.environ.copy()
    for key in ('VEGAREVIVE_THERMAL_SUPERVISED', 'VEGAREVIVE_THERMAL_MAX_AGE', 'VEGAREVIVE_WATCHDOG_PID'):
        env.pop(key, None)
    if heartbeat is not None:
        if not lease_is_fresh(heartbeat, maximum_age_s):
            return 2
        env.update(VEGAREVIVE_THERMAL_SUPERVISED=heartbeat, VEGAREVIVE_THERMAL_MAX_AGE=str(maximum_age_s),
                   VEGAREVIVE_WATCHDOG_PID=str(os.getpid()))
    process = subprocess.Popen(command, stdin=subprocess.DEVNULL, env=env)
    started = time.monotonic()
    while process.poll() is None:
        now = time.monotonic()
        lease_valid = heartbeat is None or lease_is_fresh(heartbeat, maximum_age_s)
        over_memory=bool(memory_limit_bytes and process_group_rss(os.getpgrp())>memory_limit_bytes)
        if canceled or over_memory or not lease_valid or os.getppid() != parent_pid or now - started > timeout + 1:
            # The watchdog, numerical target and its children share this new
            # session. No unrelated process is admitted to that group.
            os.killpg(os.getpgrp(), signal.SIGKILL)
        time.sleep(0.025)
    return process.returncode


if __name__ == '__main__':
    if len(sys.argv) not in (5, 7, 8) or sys.argv[1] != '--worker':
        raise SystemExit('Internal watchdog entry point. Use validation.stock for attended workloads.')
    lease = (sys.argv[5], float(sys.argv[6])) if len(sys.argv) >= 7 else (None, None)
    raise SystemExit(worker(int(sys.argv[2]), float(sys.argv[3]), json.loads(sys.argv[4]), *lease, int(sys.argv[7]) if len(sys.argv)==8 else 0))
