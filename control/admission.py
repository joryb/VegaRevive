"""Local administrator trust boundary for the one supported live write."""

from contextlib import contextmanager
from dataclasses import dataclass
from hashlib import sha256
import json
import math
import os
from pathlib import Path
import platform
import pwd
import re
import stat

from .sysfs import BDF, PCI_ROOT, ControlError, read

POLICIES = Path("/etc/vegarevive/admission")
STATE = Path("/var/lib/vegarevive/trials")
SMOKE = Path("/usr/libexec/vegarevive/gfx900-smoke")
DRI_DEBUG = Path("/sys/kernel/debug/dri")
DIGEST = re.compile(r"[a-f0-9]{64}")
JSON_LIMIT = 64 * 1024


@contextmanager
def protected_directory(path, *, create=False):
    """Walk from / without following links or trusting writable ancestors."""
    path = Path(path)
    if not path.is_absolute() or ".." in path.parts or path.anchor != "/":
        raise ControlError("administrator path must be absolute and canonical")
    flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
    fd = os.open("/", flags)
    try:
        check_owner(os.fstat(fd), stat.S_ISDIR, "administrator root directory")
        for component in path.parts[1:]:
            if create:
                try:
                    os.mkdir(component, 0o700, dir_fd=fd)
                except FileExistsError:
                    pass
            next_fd = os.open(component, flags, dir_fd=fd)
            os.close(fd)
            fd = next_fd
            check_owner(os.fstat(fd), stat.S_ISDIR, "administrator directory")
        yield fd
    finally:
        os.close(fd)


def check_owner(info, expected_type, label):
    if info.st_uid != 0 or info.st_mode & 0o022 or not expected_type(info.st_mode):
        raise ControlError(f"{label} must be root-owned, correctly typed, and not group/world writable")


@contextmanager
def protected_file(path):
    path = Path(path)
    with protected_directory(path.parent) as parent:
        fd = os.open(path.name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=parent)
        with os.fdopen(fd, "rb") as handle:
            check_owner(os.fstat(handle.fileno()), stat.S_ISREG, "administrator file")
            yield handle


@contextmanager
def regular_file(path):
    """Open a caller-provided input without following a final symlink or blocking on a FIFO."""
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, "rb") as handle:
        if not stat.S_ISREG(os.fstat(handle.fileno()).st_mode):
            raise ControlError("expected a regular input file")
        yield handle


def bounded_bytes(handle, limit=JSON_LIMIT):
    data = handle.read(limit + 1)
    if not data or len(data) > limit:
        raise ControlError(f"expected a nonempty file no larger than {limit} bytes")
    return data


def strict_json(raw):
    def pairs(entries):
        result = {}
        for key, value in entries:
            if key in result:
                raise ControlError(f"duplicate JSON key: {key}")
            result[key] = value
        return result

    def reject_constant(value):
        raise ControlError(f"invalid JSON constant: {value}")

    def finite_float(value):
        parsed = float(value)
        if not math.isfinite(parsed):
            reject_constant(value)
        return parsed

    try:
        result = json.loads(raw, object_pairs_hook=pairs, parse_constant=reject_constant, parse_float=finite_float)
    except (ValueError, RecursionError) as exc:
        raise ControlError("invalid JSON input") from exc
    if not isinstance(result, dict):
        raise ControlError("expected a JSON object")
    return result


def canonical_live_device(device):
    path = device.path
    return (BDF.fullmatch(path.name) is not None and path == PCI_ROOT / path.name and
            path.resolve().is_relative_to("/sys/devices"))


def live_vbios_digest(device):
    if not canonical_live_device(device):
        raise ControlError("expected an actual PCI sysfs device")
    bdf = device.path.name
    cards = [p for p in (device.path / "drm").glob("card*") if re.fullmatch(r"card[0-9]+", p.name)]
    if len(cards) != 1:
        raise ControlError("unable to bind one DRM primary minor to the selected PCI device")
    match = re.fullmatch(r"226:([0-9]+)", read(cards[0] / "dev") or "")
    if not match:
        raise ControlError("invalid DRM primary minor")
    debug = DRI_DEBUG / match[1]
    with protected_file(debug / "name") as handle:
        name = bounded_bytes(handle, 4096).decode("ascii").split()
    if not name or name[0] != "amdgpu" or f"dev={bdf}" not in name:
        raise ControlError("DRM debugfs name does not match the selected PCI device")
    with protected_file(debug / "amdgpu_vbios") as handle:
        return sha256(bounded_bytes(handle, 2 * 1024 * 1024)).hexdigest()


@dataclass(frozen=True)
class PowerAdmission:
    bdf: str
    fingerprint: str
    kernel_release: str
    runtime_vbios_sha256: str
    spi_sha256: str
    policy_sha256: str
    workload_sha256: str
    workload_uid: int

    def check_identity(self, device):
        if (not canonical_live_device(device) or device.path.name != self.bdf or
                device.fingerprint() != self.fingerprint or platform.release() != self.kernel_release or
                live_vbios_digest(device) != self.runtime_vbios_sha256):
            raise ControlError("live PCI, driver, kernel or VBIOS identity does not match the administrator record")

    def evidence(self):
        return {name: getattr(self, name) for name in self.__dataclass_fields__}


def review_record(record, envelope_raw, *, bdf, fingerprint, kernel, vbios):
    """Validate the record's bindings. Filesystem trust is checked separately."""
    if (type(record.get("schema_version")) is not int or record["schema_version"] != 1 or
            record.get("hardware") != "physical" or
            record.get("operation") != "lower-power-cap-trial" or
            record.get("validation_status") != "VERIFIED"):
        raise ControlError("administrator record does not admit this physical operation")
    if not all(isinstance(record.get(k), str) and DIGEST.fullmatch(record[k])
               for k in ("fingerprint", "runtime_vbios_sha256", "spi_sha256", "policy_sha256", "workload_sha256")):
        raise ControlError("administrator record requires exact digest bindings")
    uid = record.get("workload_uid")
    if type(uid) is not int or uid < 1000:
        raise ControlError("workload must run under a specified non-root operator account")
    expected = {"bdf": bdf, "fingerprint": fingerprint, "kernel_release": kernel,
                "runtime_vbios_sha256": vbios, "policy_sha256": sha256(envelope_raw).hexdigest()}
    if any(record.get(key) != value for key, value in expected.items()):
        raise ControlError("administrator record does not match device, firmware, kernel or policy bytes")
    return PowerAdmission(**expected, spi_sha256=record["spi_sha256"],
                          workload_sha256=record["workload_sha256"], workload_uid=uid)


def load_power_admission(device, envelope_path):
    if os.geteuid() != 0 or not canonical_live_device(device):
        raise ControlError("a local administrator and a real PCI sysfs device are required")
    bdf = device.path.name
    # The untrusted policy is data only. Authorize its exact bytes from a separate fixed location.
    with regular_file(envelope_path) as handle:
        raw = bounded_bytes(handle)
    with protected_file(POLICIES / f"{bdf}.json") as handle:
        record = strict_json(bounded_bytes(handle))
    admission = review_record(record, raw, bdf=bdf, fingerprint=device.fingerprint(),
                              kernel=platform.release(), vbios=live_vbios_digest(device))
    return strict_json(raw), admission


@contextmanager
def admitted_workload(admission):
    """Keep the verified executable open until it can be executed without root."""
    try:
        account = pwd.getpwuid(admission.workload_uid)
    except (KeyError, OverflowError) as exc:
        raise ControlError("reviewed non-root workload account is unavailable") from exc
    if account.pw_gid == 0:
        raise ControlError("workload account must not use the root primary group")
    # Only assign groups attached to the dedicated GPU nodes. Even an operator
    # account with sudo/docker/etc. membership acquires no such supplemental groups.
    node_groups = set()
    for path in (Path("/dev/kfd"), *Path("/dev/dri").glob("renderD*")):
        try:
            node = path.stat()
        except FileNotFoundError:
            continue
        if stat.S_ISCHR(node.st_mode) and node.st_gid != 0:
            node_groups.add(node.st_gid)
    groups = sorted(node_groups.intersection(os.getgrouplist(account.pw_name, account.pw_gid)))
    with protected_file(SMOKE) as handle:
        if not os.fstat(handle.fileno()).st_mode & stat.S_IROTH or not os.fstat(handle.fileno()).st_mode & stat.S_IXOTH:
            raise ControlError("reviewed workload must be readable and executable by its non-root account")
        payload = bounded_bytes(handle, 64 * 1024 * 1024)
        if payload[:4] != b"\x7fELF" or sha256(payload).hexdigest() != admission.workload_sha256:
            raise ControlError("reviewed workload ELF or digest mismatch")
        handle.seek(0)
        fd = handle.fileno()
        yield f"/proc/self/fd/{fd}", {
            "pass_fds": (fd,), "user": account.pw_uid, "group": account.pw_gid, "extra_groups": groups,
            "env": {"PATH": "/usr/bin:/bin", "LC_ALL": "C", "HOME": "/nonexistent"}, "cwd": "/", "umask": 0o077,
        }
