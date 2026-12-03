"""Rank repeated optimization evidence while rejecting mismatched or unhealthy trials."""
import argparse
import json
from pathlib import Path
from statistics import median, pstdev
from .stability import finite
OBJECTIVES = ("throughput", "efficiency", "min_power", "stability", "balanced")


def metric(row):
    if not isinstance(row, dict):
        return None
    samples = row.get("samples")
    if (row.get("scope") not in ("synthetic", "physical_gpu") or row.get("status") != "PASS"
            or row.get("restored") is not True or row.get("correct") is not True
            or row.get("policy_admitted") is not True or row.get("driver_faults") != []
            or not isinstance(samples, list) or len(samples) < 3):
        return None
    fields = ("throughput", "power_W", "temperature_C", "clock_MHz")
    for sample in samples:
        if (not isinstance(sample, dict) or any(not finite(sample.get(k)) or sample[k] <= 0 for k in fields)
                or sample.get("correct") is not True or sample.get("cooling_ok") is not True):
            return None
    limits = row.get("limits", {})
    if not isinstance(limits, dict):
        return None
    bounds = [limits.get(k) for k in ("power_W", "temperature_C", "clock_MHz")]
    if any(not finite(v) or v <= 0 for v in bounds):
        return None
    if any(s["power_W"] > bounds[0] or s["temperature_C"] >= bounds[1] or s["clock_MHz"] > bounds[2] for s in samples):
        return None
    rates = [s["throughput"] for s in samples]
    clocks = [s["clock_MHz"] for s in samples]
    rate, watts = median(rates), median(s["power_W"] for s in samples)
    stability = 1 / (1 + pstdev(rates)/rate + pstdev(clocks)/median(clocks))
    return {"throughput": rate, "efficiency": rate/watts, "min_power": -watts, "stability": stability}


def evaluate(baseline, trials, objective):
    if objective not in OBJECTIVES:
        raise ValueError("unsupported optimization objective")
    reference = metric(baseline)
    if reference is None or not baseline.get("fingerprint") or not baseline.get("workload_sha256"):
        raise ValueError("valid repeated baseline and identity required")
    accepted, rejected = [], []
    for index, trial in enumerate(trials):
        measured = metric(trial)
        if measured is None or any(trial.get(k) != baseline.get(k) for k in
                                   ("scope", "fingerprint", "workload_sha256", "limits")):
            rejected.append({"index": index, "status": "FAIL", "reason": "measurement, policy, scope or identity gate"})
            continue
        score = (measured["throughput"]/reference["throughput"] *
                 measured["efficiency"]/reference["efficiency"] * measured["stability"]
                 if objective == "balanced" else measured[objective])
        accepted.append({"index": index, "score": score, "metrics": measured})
    accepted.sort(key=lambda r: (-r["score"], r["index"]))
    return {"status": "PASS", "scope": baseline["scope"], "hardware_certification": "NOT_RUN",
            "objective": objective, "ranking": accepted, "rejected": rejected,
            "selection": accepted[0]["index"] if accepted else None}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("fixture", type=Path)
    p.add_argument("--objective", choices=OBJECTIVES, default="efficiency")
    args = p.parse_args()
    try:
        data = json.loads(args.fixture.read_text())
        print(json.dumps(evaluate(data["baseline"], data["trials"], args.objective), indent=2))
    except (ValueError, TypeError, KeyError, OSError) as exc:
        p.exit(2, f"Optimization: {exc}\n")


if __name__ == "__main__":
    main()
