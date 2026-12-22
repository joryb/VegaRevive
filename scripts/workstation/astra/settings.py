#!/usr/bin/python3 -I
"""Root helper. The only accepted inputs are seven bounded decimal integers.
Paths and supported identities are fixed. Imported unprivileged for status."""

import fcntl
import os
import re
import subprocess
import sys
from pathlib import Path

STATE = Path("/run/vegarevive-astra")
PCI = Path("/sys/bus/pci/devices")
CPU = Path("/sys/devices/system/cpu/intel_pstate")
SLOTS = ("03", "06")
OEM = (110, 260)
BIOS = ("113-D0513500-S00", "113-D0513300-C104")
DEFAULTS = (110, 0, 260, 0, 35, 100, 1)


def check(ok, why):
    if not ok:
        raise ValueError(why)


def read(path):
    return path.read_text().strip()


def number(path):
    return int(read(path))


def device(i):
    return PCI / ("0000:" + SLOTS[i] + ":00.0")


def hw(i):
    (sensor,) = (device(i) / "hwmon").glob("hwmon*")
    return sensor


def clocks(i):
    table = re.findall(r"^(\d+):\s*(\d+)Mhz", read(device(i) / "pp_dpm_sclk"), re.M | re.I)
    check([int(k) for k, _ in table] == list(range(8)), "Unknown GPU clock table")
    values = [int(f) for _, f in table]
    check(values == sorted(values) and values[-1] == 1500, "Non-stock GPU clocks")
    return values


def validate(cfg, limits, levels, minimum):
    check(len(cfg) == 7 and all(type(x) is int for x in cfg), "Invalid profile")
    for i in range(2):
        watts, mhz = cfg[2 * i : 2 * i + 2]
        low, high, default = limits[i]
        check(
            default == OEM[i] * 1000000 and max(1, low) <= watts * 1000000 <= min(high, default),
            "Outside OEM cap range",
        )
        check(mhz == 0 or mhz in levels[i][:-1], "Only lower factory states supported")
    check(35 <= cfg[4] <= 100, "Bad fan floor")
    check(max(1, minimum) <= cfg[5] <= 100 and cfg[6] in (0, 1), "Bad CPU policy")


def snapshot():
    caps = []
    for i in range(2):
        mode = read(device(i) / "power_dpm_force_performance_level")
        check(mode in ("auto", "manual"), "Unsupported GPU mode")
        state = STATE / ("clock" + SLOTS[i])
        mhz = 0 if mode == "auto" else (number(state) if state.exists() else -1)
        cap = number(hw(i) / "power1_cap")
        check(cap % 1000000 == 0, "Unexpected fractional cap")
        caps.extend([cap // 1000000, mhz])
    return (
        *caps,
        number(STATE / "floor") if (STATE / "floor").exists() else 35,
        number(CPU / "max_perf_pct"),
        1 - number(CPU / "no_turbo"),
    )


def save(name, n):
    tmp = STATE / (name + ".tmp")
    tmp.write_text(str(n) + "\n")
    tmp.chmod(0o644)
    tmp.replace(STATE / name)


def write(path, value):
    path.write_text(str(value) + "\n")
    check(read(path) == str(value), "Readback mismatch for " + path.name)


def change(i, n):
    if i in (0, 2):
        write(hw(i // 2) / "power1_cap", n * 1000000)
        save("cap" + SLOTS[i // 2], n)
    elif i in (1, 3):
        j = i // 2
        mode = device(j) / "power_dpm_force_performance_level"
        if n:
            write(mode, "manual")
            mask = " ".join(map(str, range(clocks(j).index(n) + 1)))
            (device(j) / "pp_dpm_sclk").write_text(mask + "\n")
            check(read(mode) == "manual", "Driver rejected manual clock state")
        else:
            write(mode, "auto")
        save("clock" + SLOTS[j], n)
    elif i == 4:
        save("floor", n)
    elif i == 5:
        write(CPU / "max_perf_pct", n)
    elif i == 6:
        write(CPU / "no_turbo", 1 - n)
    else:
        raise ValueError("Unknown field")


def inspect():
    check(read(Path("/sys/class/dmi/id/board_name")) == "X99-A", "Unexpected board")
    check("E5-2690 v4" in read(Path("/proc/cpuinfo")), "Unexpected CPU")
    check(
        subprocess.run(
            ["/usr/bin/systemctl", "is-active", "--quiet", "vr-wathai"], timeout=3
        ).returncode
        == 0,
        "Fan service unavailable",
    )
    (fan,) = [p.parent for p in Path("/sys/class/hwmon").glob("*/name") if read(p) == "nct6791"]
    check(
        number(fan / "fan4_input") >= 2000
        and number(fan / "pwm4_enable") == 1
        and number(fan / "pwm4_mode") == 1,
        "Check cooling",
    )
    limits = []
    for i in range(2):
        d = device(i)
        h = hw(i)
        check(
            [read(d / f) for f in ("vendor", "device", "revision", "vbios_version")]
            == ["0x1002", "0x6860", ("0x06", "0x00")[i], BIOS[i]],
            "GPU identity changed",
        )
        check(read(h / "name") == "amdgpu", "Unexpected sensors")
        check(
            all(1000 <= number(h / f"temp{k}_input") < 70000 for k in (1, 2, 3)),
            "Check GPU temperatures",
        )
        limits.append([number(h / ("power1_cap_" + f)) for f in ("min", "max", "default")])
    return limits, [clocks(0), clocks(1)], number(CPU / "min_perf_pct")


def transaction(old, new):
    changed = []
    try:
        for i in (4, 0, 2, 1, 3, 6, 5):
            if new[i] != old[i]:
                changed.append(i)
                change(i, new[i])
        check(snapshot() == new, "Profile did not stick")
    except Exception as exc:
        failed = []
        for i in reversed(changed):
            try:
                change(i, old[i])
            except Exception:
                failed.append(str(i))
        if failed:
            raise RuntimeError("Rollback incomplete. Check fields " + ",".join(failed)) from exc
        raise


def approved():
    """Pin expected limits once, before the guarded process is spawned."""
    out = {}
    for i, slot in enumerate(SLOTS):
        limit = STATE / ("cap" + slot)
        clock = STATE / ("clock" + slot)
        if STATE.exists():
            check(
                STATE.stat().st_uid == 0
                and not STATE.is_symlink()
                and not STATE.stat().st_mode & 0o022,
                "Untrusted settings",
            )
        for path in [limit, clock]:
            if path.exists():
                check(
                    path.stat().st_uid == 0
                    and not path.is_symlink()
                    and not path.stat().st_mode & 0o022,
                    "Untrusted profile",
                )
        cap = number(limit) if limit.exists() else OEM[i]
        ceiling = number(clock) if clock.exists() else 0
        check(1 <= cap <= OEM[i] and (not ceiling or ceiling in clocks(i)[:-1]), "Unsafe settings")
        check(number(hw(i) / "power1_cap_default") == OEM[i] * 1000000, "OEM limit changed")
        out[slot] = (cap, "manual" if ceiling else "auto")
    return out


def server_running():
    for p in Path("/proc").glob("[0-9]*/comm"):
        try:
            if read(p) == "llama-server":
                return True
        except ProcessLookupError:
            pass
        except FileNotFoundError:
            pass
    return False


def main():
    check(os.geteuid() == 0, "Administrator authentication required")
    os.umask(0o022)
    STATE.mkdir(mode=0o755, exist_ok=True)
    check(
        STATE.stat().st_uid == 0 and not STATE.is_symlink() and not STATE.stat().st_mode & 0o022,
        "Unsafe state directory",
    )
    with (STATE / "lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        check(
            len(sys.argv) == 15 and all(re.fullmatch(r"[0-9]{1,4}", s) for s in sys.argv[1:]),
            "Expected current and proposed profiles",
        )
        old = tuple(map(int, sys.argv[1:8]))
        new = tuple(map(int, sys.argv[8:]))
        limits = inspect()
        validate(old, *limits)
        validate(new, *limits)
        check(old == snapshot(), "Settings changed. Reopen Settings.")
        if old[:4] != new[:4]:
            check(not server_running(), "Stop Qwen Local before changing GPU settings")
            check(
                all(number(device(i) / "gpu_busy_percent") < 15 for i in range(2)),
                "GPU busy. Retry when idle.",
            )
        transaction(old, new)
        print("Saved and checked. Settings last until reboot.")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        sys.exit(str(exc))
