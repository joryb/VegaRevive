"""Classify a run from synchronized correctness, telemetry and fault evidence."""

import math

STAGES = {
    "initial": (0, 1),
    "short": (60, 3),
    "sustained": (1800, 20),
    "thermal_equilibrium": (7200, 20),
    "extended": (28800, 20),
    "production": (86400, 20),
}


def finite(value):
    try:
        return type(value) in (int, float) and math.isfinite(value)
    except OverflowError:
        return False


def assess(samples, stage, temperature_maximum, max_gap_seconds=5):
    duration_needed, points_needed = STAGES[stage]
    if (not finite(temperature_maximum) or not 0 < temperature_maximum <= 90000 or
            not finite(max_gap_seconds) or max_gap_seconds <= 0):
        raise ValueError("invalid certification limits")
    # Input samples are ordered acquisition evidence. Throughput and power are
    # optional measurements and are not substituted for correctness/fault data.
    if not samples:
        return {"status": "BLOCKED", "reason": "missing synchronized sample evidence"}
    last = None
    correctness = 0
    for row in samples:
        t, temp = row.get("seconds"), row.get("max_temp_mC")
        if row.get("correct") is False or row.get("fault") is True:
            return {"status": "FAIL", "reason": "incorrect numerical output or observed fault"}
        if not finite(t) or not finite(temp) or temp <= 0 or row.get("fault") is not False:
            return {"status": "BLOCKED", "reason": "missing elapsed time, temperatures, or fault evidence"}
        if temp >= temperature_maximum:
            return {"status": "FAIL", "reason": "thermal limit reached"}
        if last is not None and (t <= last or t - last > max_gap_seconds):
            return {"status": "BLOCKED", "reason": "nonmonotonic timeline or telemetry gap"}
        last = t
        correctness += row.get("correct") is True
    elapsed = last - samples[0]["seconds"]
    if elapsed < duration_needed or correctness < points_needed:
        return {"status": "NOT_RUN", "reason": "insufficient duration or correctness checks",
                "seconds": elapsed, "correctness_checks": correctness}
    if stage in ("thermal_equilibrium", "extended", "production"):
        before = [row["max_temp_mC"] for row in samples if last - 600 <= row["seconds"] < last - 300]
        after = [row["max_temp_mC"] for row in samples if last - 300 <= row["seconds"] <= last]
        if not before or not after or abs(sum(before)/len(before) - sum(after)/len(after)) > 2000:
            return {"status": "NOT_RUN", "reason": "thermal plateau not observed in final windows"}
    return {"status": "PASS", "seconds": elapsed, "correctness_checks": correctness,
            "stage": stage, "peak_temp_mC": max(row["max_temp_mC"] for row in samples)}
