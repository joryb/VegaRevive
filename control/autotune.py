"""Offline selection for one-axis power-cap experiments."""

import statistics

from .stability import finite


def rank_trials(baseline, trials, objective, minimum_improvement=0.02):
    if objective not in ("throughput", "efficiency"):
        raise ValueError("expected throughput or efficiency")
    if not finite(minimum_improvement) or minimum_improvement < 0:
        raise ValueError("minimum improvement must be finite and nonnegative")
    if not baseline.get("fingerprint") or not baseline.get("workload_sha256"):
        raise ValueError("baseline must name a physical-card fingerprint and workload digest")

    def score(trial):
        if not trial.get("restored") or trial.get("certification", {}).get("status") != "PASS":
            return None
        if any(trial.get(key) != baseline[key] for key in ("fingerprint", "workload_sha256")):
            return None
        rates = trial.get("repeated_throughput", [])
        watts = trial.get("repeated_power_W", [])
        if len(rates) < 3 or any(not finite(n) or n <= 0 for n in rates):
            return None
        if objective == "throughput":
            return statistics.median(rates)
        if len(watts) != len(rates) or any(not finite(n) or n <= 0 for n in watts):
            return None
        return statistics.median(r / w for r, w in zip(rates, watts))

    cap = baseline.get("cap_uW")
    start = score(baseline)
    if start is None or type(cap) is not int or cap <= 0:
        raise ValueError("verified and repeated baseline required")
    eligible = []
    for row in trials:
        target = row.get("cap_uW")
        value = score(row)
        if type(target) is int and 0 < target < cap and value is not None:
            eligible.append((value, -target, row))
    recommendation = max(eligible, key=lambda item: item[:2]) if eligible else None
    if not recommendation or recommendation[0] <= start * (1 + minimum_improvement):
        return {"status": "VERIFIED" if eligible else "BLOCKED", "selection": "baseline",
                "eligible_trials": len(eligible)}
    value, _, trial = recommendation
    return {"status": "EXPERIMENTAL", "selection": "candidate_for_review", "cap_uW": trial["cap_uW"],
            "improvement": value / start - 1, "eligible_trials": len(eligible)}


def power_ladder(baseline_uW, floor_uW, step_uW, steps):
    values = (baseline_uW, floor_uW, step_uW, steps)
    if (any(type(v) is not int or v <= 0 for v in values) or steps > 16 or floor_uW >= baseline_uW
            or step_uW * 20 > baseline_uW):
        raise ValueError("require a positive floor below baseline and decrements at most 5 percent")
    return [value for n in range(1, steps + 1) if (value := baseline_uW - n * step_uW) >= floor_uW]
