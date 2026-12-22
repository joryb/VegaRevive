#!/usr/bin/env python3
"""VegaRevive Monitor — read-only dual MI25 dashboard for Ubuntu."""

import glob
import os
import re

# ── hardware paths ──────────────────────────────────────────────────────────
BDF_BROWN = "0000:03:00.0"
BDF_GREEN = "0000:06:00.0"
KFD_TOPO = "/sys/class/kfd/kfd/topology/nodes"

CARDS = [
    dict(
        label="BROWN MI25", bdf=BDF_BROWN, loc_id=768, color=(0.85, 0.62, 0.13), sw_cap=109, hw_cap=110
    ),
    dict(
        label="GREEN MI25", bdf=BDF_GREEN, loc_id=1536, color=(0.30, 0.85, 0.55), sw_cap=250, hw_cap=260
    ),
]

HIST = 120  # samples kept (≈2 min)
T_WARN = 70.0  # °C
RPM_WARN = 2000  # fan RPM
W, H = 1280, 800  # default window size
CHART_H = 100  # chart height in px
TICK = 1000  # refresh interval ms


# ── sysfs readers ───────────────────────────────────────────────────────────
def _read(path):
    try:
        with open(path) as f:
            return int(f.read().strip())
    except Exception:
        return None


def _read_s(path):
    try:
        with open(path) as f:
            return f.read().strip()
    except Exception:
        return None


def _hwmon_dir(bdf):
    hits = glob.glob(f"/sys/bus/pci/devices/{bdf}/hwmon/hwmon*")
    return hits[0] if hits else None


def _fan_hwmon():
    for d in sorted(glob.glob("/sys/class/hwmon/hwmon*")):
        if _read_s(os.path.join(d, "name")) == "nct6791":
            return d
    return None


# ── CU detection from KFD topology ──────────────────────────────────────────
def _detect_cus():
    """Return {location_id: cu_count} or empty dict on failure."""
    result = {}
    for node_dir in sorted(glob.glob(os.path.join(KFD_TOPO, "*/properties"))):
        kv = {}
        try:
            with open(node_dir) as f:
                for line in f:
                    parts = line.split()
                    if len(parts) >= 2:
                        kv[parts[0]] = parts[1]
        except Exception:
            continue
        loc = kv.get("location_id")
        if loc is None:
            continue
        try:
            loc = int(loc)
        except ValueError:
            continue
        if loc not in (768, 1536):
            continue  # skip CPU / other nodes
        simd = kv.get("simd_count")
        spcu = kv.get("simd_per_cu")
        if simd and spcu:
            try:
                result[loc] = int(simd) // int(spcu)
            except (ValueError, ZeroDivisionError):
                pass
    return result


# ── data model ──────────────────────────────────────────────────────────────
class CardData:
    """Snapshot of one MI25 for a single tick."""

    __slots__ = ("gpu_c", "hot_c", "hbm_c", "mv", "watts", "cap_w", "util", "vram_used", "vram_total")

    def __init__(self):
        self.gpu_c = self.hot_c = self.hbm_c = None
        self.mv = self.watts = self.cap_w = None
        self.util = self.vram_used = self.vram_total = None

    def temp_warn(self):
        temps = [t for t in (self.gpu_c, self.hot_c, self.hbm_c) if t is not None]
        return bool(temps) and max(temps) >= T_WARN


class Monitor:
    def __init__(self):
        self.cards = [CardData(), CardData()]
        self.fan_rpm = None
        self.driver_brown = None
        self.driver_green = None
        self.cu_counts = {}
        self.sys_ram_gb = None
        self.hist = {
            "util": [[], []],
            "power": [],
            "temp": [[], []],
        }
        self._hwmon = [_hwmon_dir(c["bdf"]) for c in CARDS]
        self._fan_dir = _fan_hwmon()
        self._detect()

    def _detect(self):
        self.cu_counts = _detect_cus()
        self.driver_brown = _read_s("/sys/module/amdgpu/parameters/vegarevive64")
        self.driver_green = _read_s("/sys/module/amdgpu/parameters/vegarevive_green_dp")
        meminfo = _read_s("/proc/meminfo") or ""
        m = re.search(r"MemTotal:\s+(\d+)\s+kB", meminfo)
        if m:
            self.sys_ram_gb = int(m.group(1)) / (1024**2)

    def poll(self):
        for i, (cfg, hw) in enumerate(zip(CARDS, self._hwmon)):
            cd = self.cards[i]
            if hw:
                t1 = _read(os.path.join(hw, "temp1_input"))
                t2 = _read(os.path.join(hw, "temp2_input"))
                t3 = _read(os.path.join(hw, "temp3_input"))
                cd.gpu_c = t1 / 1000.0 if t1 is not None and 1000 <= t1 < 150000 else None
                cd.hot_c = t2 / 1000.0 if t2 is not None and 1000 <= t2 < 150000 else None
                cd.hbm_c = t3 / 1000.0 if t3 is not None and 1000 <= t3 < 150000 else None
                cd.mv = _read(os.path.join(hw, "in0_input"))
                p1 = _read(os.path.join(hw, "power1_input"))
                cd.watts = p1 / 1e6 if p1 is not None else None
                pc = _read(os.path.join(hw, "power1_cap"))
                cd.cap_w = pc / 1e6 if pc is not None else None
                dev = f"/sys/bus/pci/devices/{cfg['bdf']}"
                cd.util = _read(os.path.join(dev, "gpu_busy_percent"))
                vu = _read(os.path.join(dev, "mem_info_vram_used"))
                vt = _read(os.path.join(dev, "mem_info_vram_total"))
                cd.vram_used = vu / (1024**3) if vu is not None else None
                cd.vram_total = vt / (1024**3) if vt is not None else None

        if self._fan_dir:
            rpm = _read(os.path.join(self._fan_dir, "fan4_input"))
            self.fan_rpm = rpm  # None if unavailable

        # push history
        for i in range(2):
            cd = self.cards[i]
            self.hist["util"][i].append(cd.util)
            self.hist["temp"][i].append(cd.gpu_c)
        p0 = self.cards[0].watts
        p1 = self.cards[1].watts
        combined = (p0 + p1) if (p0 is not None and p1 is not None) else None
        self.hist["power"].append(combined)

        for key in ("util", "temp"):
            for i in range(2):
                if len(self.hist[key][i]) > HIST:
                    self.hist[key][i] = self.hist[key][i][-HIST:]
        if len(self.hist["power"]) > HIST:
            self.hist["power"] = self.hist["power"][-HIST:]
