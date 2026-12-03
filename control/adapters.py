"""Inspectable Vega 10 sysfs adapters and offline transaction plans."""

from hashlib import sha256
import json
import re

from .sysfs import ControlError, dpm_levels, number, od_ranges, whole_watt_cap

KERNEL = "https://docs.kernel.org/gpu/amdgpu/thermal.html"
AMDGPU_PM = ("https://github.com/torvalds/linux/blob/adc218676eef25575469234709c2d87185ca223a/"
             "drivers/gpu/drm/amd/pm/")
VEGA10 = AMDGPU_PM + "powerplay/hwmgr/vega10_hwmgr.c"
CAP_SOURCES = [AMDGPU_PM + "amdgpu_pm.c#L3139-L3178", AMDGPU_PM + "powerplay/amd_powerplay.c#L921-L983",
               AMDGPU_PM + "powerplay/hwmgr/vega10_powertune.c#L1149-L1189"]
PERFORMANCE = ("auto", "low", "high", "manual", "profile_standard", "profile_min_sclk",
               "profile_min_mclk", "profile_peak")
DPM = {"core_states": "pp_dpm_sclk", "hbm_states": "pp_dpm_mclk", "soc_states": "pp_dpm_socclk"}
PROFILE = re.compile(r"\s*(\d{1,2})\s+([A-Z0-9_]+)\s*(\*)?\s*:\s+.*", re.I)
OD_LINE = re.compile(r"\s*(\d{1,2}):\s*(\d{1,5})\s*MHz\s+(\d{1,5})\s*mV\s*", re.I)


def od_points(text):
    result = {"sclk": {}, "mclk": {}}
    domain = None
    for line in (text or "").splitlines():
        label = line.strip()
        if not label:
            continue
        if label in ("OD_SCLK:", "OD_MCLK:", "OD_RANGE:"):
            domain = label[3:-1].lower()
        elif domain in result:
            row = OD_LINE.fullmatch(line)
            if not row or int(row[1]) in result[domain] or int(row[1]) > 31:
                raise ControlError("unsupported or ambiguous legacy OverDrive table")
            result[domain][int(row[1])] = {"clock_MHz": int(row[2]), "voltage_mV": int(row[3])}
    return result


def profile_modes(text):
    output = {}
    for line in (text or "").splitlines():
        row = PROFILE.fullmatch(line)
        if row:
            idx = int(row[1])
            if idx in output:
                raise ControlError("ambiguous driver power profiles")
            output[idx] = {"name": row[2].upper(), "active": bool(row[3])}
    return output


def discover(snapshot):
    identity = snapshot.get("identity", {})
    interfaces = snapshot.get("interfaces", {})
    sensors = snapshot.get("hwmon", {})
    access = snapshot.get("hwmon_write_access", {})
    vega10 = identity.get("driver") == "amdgpu" and identity.get("device") in ("0x6860", "0x6861")

    def describe(node, unit, syntax, semantics, block, *, sensor=False):
        if sensor:
            matches = [(name, data[node]) for name, data in sensors.items() if node in data]
            value = matches[0][1] if len(matches) == 1 else None
            present = bool(matches)
            writable = access.get(matches[0][0], {}).get(node) if len(matches) == 1 else None
        else:
            detail = interfaces.get(node, {})
            value = detail.get("text")
            present = bool(detail.get("present"))
            writable = detail.get("writable")
        return {"node": node, "unit": unit, "present": present, "writable_as_caller": writable,
                "readback": value, "documented_syntax": syntax, "semantics": semantics,
                "live_write": block, "platform_match": vega10, "sources": [KERNEL, VEGA10]}

    result = {
        "power_cap": describe("power1_cap", "uW", "whole watts encoded in integer microwatts",
                              "selected cap, not measured power",
                              "administrator-admitted temporary decrease only", sensor=True),
        "voltage_frequency": describe("pp_od_clk_voltage", "MHz, mV", "s|m index clock voltage, c, r",
                                      "manual mode, staged edits, commit; HBM2 edits can change VDDC and SoC tables",
                                      "DISABLED"),
        "performance_level": describe("power_dpm_force_performance_level", None, "named driver mode",
                                      "read current mode; check target before and after", "DISABLED"),
        "power_profile": describe("pp_power_profile_mode", None, "observed preset index",
                                  "custom coefficients are excluded from previews", "DISABLED"),
        "fan_pwm": describe("pwm1", "0..255", "integer PWM after entering manual mode",
                            "PWM readback is not tachometer feedback", "DISABLED", sensor=True),
        "powerplay": describe("pp_table", "bytes", None,
                              "binary upload can reinitialize power management; inspection only", "DISABLED"),
    }
    for name, node in DPM.items():
        result[name] = describe(node, "state indices", "space-separated state indices",
                                "Vega 10 uses lowest/highest states as inclusive bounds; the current-state marker "
                                "does not expose the previous allowed range", "DISABLED")
    result["fan_curve"] = {
        "live_write": "DISABLED", "node": None,
        "semantics": "external simulated cooling policy; onboard firmware curve support unestablished",
        "sources": [KERNEL],
    }
    if len(sensors) == 1:
        board = next(iter(sensors.values()))
        result["power_cap"]["driver_limits_uW"] = [number(board.get(k)) for k in ("power1_cap_min", "power1_cap_max")]
        result["fan_pwm"]["fan_mode"] = number(board.get("pwm1_enable"))
    result["power_cap"]["sources"] = [KERNEL, *CAP_SOURCES]
    result["power_cap"]["enforcement"] = "driver caches readback; requires independent workload telemetry"
    od = result["voltage_frequency"]
    try:
        od["observed_states"] = od_points(od["readback"])
        od["driver_ranges"] = od_ranges(od["readback"])
    except ControlError as exc:
        od["parse_error"] = str(exc)
    return result


def plan(snapshot, kind, request):
    if not isinstance(request, dict):
        raise ControlError("adapter request must be a structured object")
    capabilities = discover(snapshot)
    if kind not in capabilities or kind in ("powerplay", "fan_curve"):
        raise ControlError("adapter has no offline write encoding")
    capability = capabilities[kind]
    if not capability["present"] or not capability["platform_match"]:
        raise ControlError("observed Vega 10 interface is required")
    identity = snapshot["identity"]
    if not snapshot.get("fingerprint"):
        raise ControlError("device fingerprint required")
    node, current = capability["node"], capability["readback"]
    steps, rollback = [], []

    def keys(*expected):
        if set(request) != set(expected):
            raise ControlError("unexpected or missing request fields")

    def step(target_node, value):
        return {"node": target_node, "value": str(value)}

    mode = snapshot["interfaces"].get("power_dpm_force_performance_level", {}).get("text")
    if mode == "profile_peak" and (kind in DPM or kind in ("voltage_frequency", "power_profile")):
        raise ControlError("leaving Vega 10 peak profile changes fan mode as a side effect")
    if kind == "power_cap":
        keys("microwatts")
        cap = request["microwatts"]
        minimum, maximum = capability.get("driver_limits_uW", [None, None])
        old = number(current)
        if (not whole_watt_cap(cap) or not whole_watt_cap(old) or None in (minimum, maximum)
                or not minimum <= cap < old <= maximum):
            raise ControlError("power-cap preview must reduce the cap within driver limits using whole watts")
        steps = [step(node, cap)]
        rollback = [step(node, old)]
        check = {"cap_uW": cap}
    elif kind == "voltage_frequency":
        keys("domain", "level", "clock_MHz", "voltage_mV", "expected")
        domain, level = request["domain"], request["level"]
        if domain not in ("sclk", "mclk") or type(level) is not int or mode not in PERFORMANCE:
            raise ControlError("expected known legacy OverDrive domain, level and mode")
        point = capability.get("observed_states", {}).get(domain, {}).get(level)
        if not point or request["expected"] != point:
            raise ControlError("legacy OverDrive original state does not match")
        proposed = {key: request[key] for key in ("clock_MHz", "voltage_mV")}
        for key, range_label in (("clock_MHz", domain.upper()), ("voltage_mV", "VDDC")):
            bound = capability["driver_ranges"].get(range_label)
            if (not bound or type(proposed[key]) is not int or
                    bound["unit"].lower() != ("mv" if range_label == "VDDC" else "mhz") or
                    not bound["minimum"] <= proposed[key] <= bound["maximum"]):
                raise ControlError("requested OverDrive value outside observed driver bounds")
        states = capability["observed_states"][domain]
        updated = [proposed["clock_MHz"] if i == level else states[i]["clock_MHz"] for i in sorted(states)]
        if updated != sorted(updated):
            raise ControlError("OverDrive clocks must be monotonic by state")
        prefix = f"{domain[0]} {level}"
        steps = [step("power_dpm_force_performance_level", "manual"),
                 step(node, f"{prefix} {proposed['clock_MHz']} {proposed['voltage_mV']}"), step(node, "c")]
        rollback = [step(node, f"{prefix} {point['clock_MHz']} {point['voltage_mV']}"), step(node, "c"),
                    step("power_dpm_force_performance_level", mode)]
        check = {"domain": domain, "level": level, **proposed, "requires_effective_clock_voltage_telemetry": True}
        if domain == "mclk":
            check["dependent_state_requires_review"] = ["VDDC lookup", "SoC dependency rows"]
    elif kind in DPM:
        keys("minimum_state", "maximum_state")
        lo, hi = request["minimum_state"], request["maximum_state"]
        levels = [r["level"] for r in dpm_levels(current) if type(r["level"]) is int]
        indices = set(levels)
        if (type(lo) is not int or type(hi) is not int or len(indices) == 0 or
                len(indices) != len(levels) or not 0 <= lo <= hi <= 31 or
                lo not in indices or hi not in indices or mode not in PERFORMANCE):
            raise ControlError("unknown/min-max DPM states or performance mode")
        steps = [step("power_dpm_force_performance_level", "manual"), step(node, f"{lo} {hi}")]
        check = {"lower_state": lo, "upper_state": hi, "previous_range_available": False}
    elif kind == "performance_level":
        keys("mode")
        if current not in PERFORMANCE or request["mode"] not in PERFORMANCE:
            raise ControlError("unsupported performance mode")
        if "profile_peak" in (current, request["mode"]):
            raise ControlError("Vega 10 peak profile changes fan mode as a side effect")
        steps = [step(node, request["mode"])]
        rollback = [step(node, current)]
        check = {"mode": request["mode"]}
    elif kind == "power_profile":
        keys("index")
        selected = request["index"]
        profiles = profile_modes(current)
        active = [idx for idx, item in profiles.items() if item["active"]]
        if (type(selected) is not int or len(active) != 1 or selected not in profiles or mode not in PERFORMANCE or
                not 0 <= selected <= 9 or not 0 <= active[0] <= 9 or
                "CUSTOM" in (profiles[selected]["name"], profiles[active[0]]["name"])):
            raise ControlError("expected known non-custom preset with known original profile")
        steps = [step("power_dpm_force_performance_level", "manual"), step(node, selected)]
        rollback = [step(node, active[0]), step("power_dpm_force_performance_level", mode)]
        check = {"active_profile": selected}
    else:
        keys("pwm")
        pwm, old, original_mode = request["pwm"], number(current), capability.get("fan_mode")
        if (type(pwm) is not int or not 0 <= pwm <= 255 or old is None or not 0 <= old <= 255
                or original_mode not in (1, 2)):
            raise ControlError("fan PWM request or current fan mode unsupported")
        steps = [step("pwm1_enable", 1), step(node, pwm)]
        rollback = [step(node, old)] if original_mode == 1 else [step("pwm1_enable", 2)]
        check = {"pwm": pwm, "tachometer_required": True}

    return {"schema_version": 1, "scope": "offline_only", "adapter": kind, "bdf": identity["bdf"],
            "fingerprint": snapshot["fingerprint"], "steps": steps, "rollback": rollback,
            "rollback_complete": bool(rollback) and "dependent_state_requires_review" not in check, "checks": check,
            "snapshot_sha256": sha256(json.dumps(snapshot, sort_keys=True, separators=(",", ":"),
                                                 allow_nan=False).encode()).hexdigest()}
