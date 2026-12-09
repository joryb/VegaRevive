"""Bounded Linux amdgpu interface discovery. Reads only unless explicitly called."""

from dataclasses import dataclass
from pathlib import Path
import hashlib
import json
import os
import re

PCI_ROOT = Path("/sys/bus/pci/devices")
BDF = re.compile(r"[0-9a-f]{4}:[0-9a-f]{2}:[0-9a-f]{2}\.[0-7]")
ATTRIBUTES = ("pp_od_clk_voltage", "pp_dpm_sclk", "pp_dpm_mclk", "pp_dpm_socclk",
              "pp_dpm_pcie", "pp_power_profile_mode", "pp_table", "power_dpm_force_performance_level")
METRICS = ("gpu_busy_percent", "mem_busy_percent", "mem_info_vram_total", "mem_info_vram_used", "mem_info_vis_vram_total",
           "current_link_speed", "current_link_width", "max_link_speed", "max_link_width", "numa_node")
SENSOR = re.compile(r"(?:temp\d+_(?:input|label|crit)|power\d+_(?:average|input|label|cap|cap_min|cap_max|cap_default)"
                    r"|freq\d+_(?:input|label)|in\d+_(?:input|label)|fan\d+_input|pwm\d+(?:_enable|_min|_max)?)")
IDENTIFIERS = ("vendor", "device", "subsystem_vendor", "subsystem_device", "revision", "unique_id", "vbios_version")
U32_MAX = (1 << 32) - 1
MICROWATTS_PER_WATT = 1_000_000


class ControlError(RuntimeError):
    """Unavailable interface, rejected request, or failed transaction."""


def read(path):
    try:
        with path.open() as handle:
            return handle.read(65536).strip()
    except (OSError, UnicodeError):
        return None


def number(value):
    return int(value) if isinstance(value, str) and re.fullmatch(r"-?[0-9]{1,20}", value) else None


def whole_watt_cap(value):
    """amdgpu hwmon parses a u32 and truncates the request to integer watts."""
    return type(value) is int and MICROWATTS_PER_WATT <= value <= U32_MAX and value % MICROWATTS_PER_WATT == 0


def od_ranges(text):
    """Parse driver-declared OD_RANGE labels with explicit recognized units."""
    result = {}
    inside = False
    for line in (text or "").splitlines():
        if line.strip() == "OD_RANGE:":
            inside = True
            continue
        if not inside:
            continue
        m = re.fullmatch(r"\s*(SCLK|MCLK|SOCCLK|VDDC):\s+([0-9]{1,8})\s*(MHz|mV)\s+([0-9]{1,8})\s*\3\s*", line, re.I)
        if m and int(m[2]) <= int(m[4]):
            if m[1].upper() in result:
                raise ControlError("ambiguous duplicate OverDrive range")
            result[m[1].upper()] = {"minimum": int(m[2]), "maximum": int(m[4]), "unit": m[3]}
    return result


def dpm_levels(text):
    result = []
    for line in (text or "").splitlines():
        match = re.fullmatch(r"\s*([0-9]{1,2}|S):\s*([0-9]{1,8})\s*MHz\s*(\*)?\s*", line, re.I)
        if match:
            result.append({"level": int(match[1]) if match[1].isdigit() else "sleep",
                           "clock_MHz": int(match[2]), "reported_active": bool(match[3])})
    return result


@dataclass
class Device:
    path: Path

    def evidence(self):
        fields = {name: read(self.path / name) for name in IDENTIFIERS}
        fields["bdf"] = self.path.name
        fields["driver"] = (self.path / "driver").resolve().name if (self.path / "driver").is_symlink() else None
        return fields

    def fingerprint(self):
        fields = self.evidence()
        unique = fields["unique_id"]
        if (fields["driver"] != "amdgpu" or fields["vendor"] != "0x1002" or
                fields["device"] not in ("0x6860", "0x6861") or not fields["vbios_version"] or
                not unique or not re.fullmatch(r"(?:0x)?[0-9a-fA-F]{1,16}", unique) or
                not int(unique, 16)):
            raise ControlError("serial-bearing Vega 10 amdgpu identity and VBIOS version required")
        # BDF is checked separately. Stable identity can survive a slot move.
        fields.pop("bdf")
        return hashlib.sha256(json.dumps(fields, sort_keys=True).encode()).hexdigest()

    def monitor(self):
        entries = [h for h in sorted((self.path / "hwmon").glob("hwmon*")) if read(h / "name") == "amdgpu"]
        if len(entries) != 1:
            raise ControlError("exactly one amdgpu hwmon instance is required")
        return entries[0]

    def cap_path(self):
        return self.monitor() / "power1_cap"

    def cap(self):
        value = number(read(self.cap_path()))
        if value is None or value <= 0:
            raise ControlError("power cap unavailable")
        return value

    def write_cap(self, value):
        if self.path.resolve().is_relative_to("/sys") or self.cap_path().resolve().is_relative_to("/sys"):
            raise ControlError("physical writes must use the admitted hardware trial")
        try:
            with os.fdopen(os.open(self.cap_path(), os.O_WRONLY | os.O_TRUNC | os.O_NOFOLLOW), "w") as handle:
                handle.write(f"{value}\n")
        except OSError as exc:
            raise ControlError(f"power cap write failed: {exc}") from exc

    def temperatures(self):
        watch = {}
        for path in sorted(self.monitor().glob("temp*_input")):
            if SENSOR.fullmatch(path.name) and (value := number(read(path))) is not None:
                watch[path.name] = value
        return watch

    def power(self):
        location = self.monitor()
        for name in ("power1_average", "power1_input"):
            if (value := number(read(location / name))) is not None and value >= 0:
                return {"node": name, "value_uW": value, "label": read(location / "power1_label")}
        return None

    def snapshot(self, include_access=True):
        observed = {}
        for name in ATTRIBUTES:
            node = self.path / name
            exists = node.is_file()
            observed[name] = {"present": exists, "writable": exists and os.access(node, os.W_OK),
                              "text": read(node) if exists and name != "pp_table" else None}
        sensors, access = {}, {}
        for monitor in sorted((self.path / "hwmon").glob("hwmon*")):
            if read(monitor / "name") == "amdgpu":
                nodes = [f for f in sorted(monitor.iterdir()) if SENSOR.fullmatch(f.name)]
                sensors[monitor.name] = {f.name: read(f) for f in nodes}
                access[monitor.name] = {f.name: os.access(f, os.W_OK) for f in nodes}
        fields = self.evidence()
        try:
            fingerprint = self.fingerprint()
        except ControlError:
            fingerprint = None
        try:
            ranges = od_ranges(observed["pp_od_clk_voltage"]["text"])
            range_error = None
        except ControlError as exc:
            ranges, range_error = {}, str(exc)
        result = {"identity": fields, "fingerprint": fingerprint, "interfaces": observed,
                "od_ranges": ranges, "od_range_error": range_error,
                "dpm_levels": {name: dpm_levels(observed[f"pp_dpm_{name}"]["text"])
                               for name in ("sclk", "mclk", "socclk")},
                "telemetry": {name: read(self.path / name) for name in METRICS}, "hwmon": sensors,
                "hwmon_write_access": access,
                "tuning": {"power_cap": "requires per-card limits and live guarded trial",
                           "clock_voltage_soc_fan_pp_table": "observation only in this release"}}
        if include_access:
            from .access import inspect_device
            result['access'] = inspect_device(self.path.name, pci_root=self.path.parent)
        return result


def device_at(root, bdf):
    if not BDF.fullmatch(bdf):
        raise ControlError("expected a lowercase PCI BDF with domain")
    device = root / bdf
    if not device.is_dir():
        raise ControlError(f"PCI device {bdf} unavailable")
    return Device(device)


def inventory(root=PCI_ROOT):
    devices = [Device(p) for p in sorted(root.glob("*")) if BDF.fullmatch(p.name) and
               read(p / "vendor") == "0x1002" and (read(p / "class") or "").startswith("0x03")]
    from .access import inspect_device, inspect_kfd
    kfd = inspect_kfd()
    observed = [d.snapshot(include_access=False) for d in devices]
    for row in observed:
        row['access'] = inspect_device(row['identity']['bdf'], pci_root=root, kfd=kfd)
    return {"schema_version": 1, "devices": observed,
            "amdgpu_ppfeaturemask": read(Path("/sys/module/amdgpu/parameters/ppfeaturemask"))}
