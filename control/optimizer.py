"""Resumable coordinate search for the synthetic GPU model."""

from hashlib import sha256
import json
import re
from statistics import median

from .admission import bounded_bytes, regular_file, strict_json
from .simulation import BASELINE, FAULTS, LIMITS, WORKLOADS, SyntheticGPU
from .trial import lock, record
from .sysfs import ControlError
from .stability import finite

OBJECTIVES = ("throughput", "efficiency", "min_power", "memory_bandwidth", "latency")
STATE = "synthetic-search.json"
MAX_ROUNDS = 4
MAX_TRIALS = 1 + 2 * len(LIMITS) * MAX_ROUNDS


def validate(spec):
    if not isinstance(spec, dict) or set(spec) - {"gpu", "workload", "objective", "axes", "repeats", "rounds",
                                                   "minimum_throughput", "faults"}:
        raise ControlError("invalid synthetic search specification")
    if not isinstance(spec.get("gpu"), str) or not re.fullmatch(r"[a-zA-Z0-9_-]{1,40}", spec["gpu"]):
        raise ControlError("expected a synthetic GPU name")
    if spec.get("workload") not in WORKLOADS or spec.get("objective") not in OBJECTIVES:
        raise ControlError("unsupported synthetic workload or objective")
    repeats = spec.get("repeats", 3)
    if type(repeats) is not int or not 3 <= repeats <= 9:
        raise ControlError("repeats must be an integer from 3 to 9")
    rounds = spec.get("rounds", 1)
    if type(rounds) is not int or not 1 <= rounds <= MAX_ROUNDS:
        raise ControlError(f"rounds must be an integer from 1 to {MAX_ROUNDS}")
    if spec["objective"] == "min_power" and "minimum_throughput" not in spec:
        raise ControlError("min_power requires an explicit throughput floor")
    floor = spec.get("minimum_throughput", 0)
    if not finite(floor) or floor < 0:
        raise ControlError("invalid throughput floor")
    axes = spec.get("axes")
    if not isinstance(axes, list) or not 1 <= len(axes) <= len(LIMITS):
        raise ControlError("expected one or more sequential search axes")
    used = set()
    for a in axes:
        if (not isinstance(a, dict) or set(a) != {"name", "step"} or not isinstance(a["name"], str) or
                a["name"] not in LIMITS or a["name"] in used):
            raise ControlError("unknown or repeated search axis")
        used.add(a["name"])
        if type(a["step"]) is not int or not 0 < a["step"] <= LIMITS[a["name"]][2]:
            raise ControlError("synthetic search increment exceeds conservative step bound")
    faults = spec.get("faults", {})
    if not isinstance(faults, dict) or any(
        not isinstance(k, str) or not re.fullmatch(r"0|[1-9][0-9]?", k)
        or int(k) > 2 * len(axes) * rounds or not isinstance(v, str) or v not in FAULTS
        for k, v in faults.items()
    ):
        raise ControlError("invalid synthetic fault schedule")


def score(outcome, objective, floor):
    if outcome.get("status") != "PASS" or outcome.get("restored") is not True:
        return None
    samples = outcome["samples"]
    rate = median(s["throughput"] for s in samples)
    if rate <= 0 or rate < floor:
        return None
    return {
        "throughput": rate,
        "efficiency": median(s["throughput"] / s["power_W"] for s in samples),
        "min_power": -median(s["power_W"] for s in samples),
        "memory_bandwidth": median(s["memory_bandwidth"] for s in samples),
        "latency": -median(s["latency_ms"] for s in samples),
    }[objective]


def canonical_json(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)


def read_search(path, digest):
    identity = {"schema_version": 2, "scope": "synthetic_only", "spec_sha256": digest}
    try:
        with regular_file(path) as handle:
            ledger = strict_json(bounded_bytes(handle, 512 * 1024))
    except FileNotFoundError:
        return {**identity, "trials": []}
    if (any(ledger.get(key) != value for key, value in identity.items()) or
            set(ledger) != {*identity, "trials"} or not isinstance(ledger["trials"], list) or
            len(ledger["trials"]) > MAX_TRIALS):
        raise ControlError("search history does not match the synthetic specification")
    return ledger


def optimize(spec, directory, *, max_new=9):
    validate(spec)
    if type(max_new) is not int or not 1 <= max_new <= MAX_TRIALS:
        raise ControlError(f"max_new must be an integer from 1 to {MAX_TRIALS}")
    digest = sha256(canonical_json(spec).encode()).hexdigest()
    with lock(directory):
        ledger = read_search(directory / STATE, digest)
        stored = len(ledger["trials"])
        fresh = 0
        backend = SyntheticGPU(spec["gpu"])
        winner = origin = round_start = dict(BASELINE)
        moves = [(axis, direction) for axis in spec["axes"] for direction in (-1, 1)]
        candidates = [None, *(moves * spec.get("rounds", 1))]
        best = None
        status = "COMPLETE"
        stop_reason = "round_limit"
        processed = 0
        for index, move in enumerate(candidates):
            # Choose both neighbors around the same origin before updating a coordinate.
            if index > 0 and index % 2:
                if (index - 1) % len(moves) == 0:
                    if index > 1 and winner == round_start:
                        stop_reason = "no_meaningful_improvement"
                        break
                    round_start = winner.copy()
                origin = winner.copy()
            proposed = winner.copy() if move is None else origin.copy()
            if move is not None:
                axis, direction = move
                proposed[axis["name"]] += direction * axis["step"]
            if index >= stored and fresh >= max_new:
                status = "PAUSED"
                stop_reason = "trial_budget"
                break
            try:
                backend.validate(proposed)
            except ControlError:
                outcome = {"hardware": "synthetic", "status": "BLOCKED", "restored": True,
                           "requested": proposed, "fingerprint": backend.identity,
                           "error": "candidate outside simulator parameter bounds"}
            else:
                fault = spec.get("faults", {}).get(str(index))
                outcome = backend.transaction(proposed, spec["workload"], spec.get("repeats", 3), fault)
            if index < stored:
                if canonical_json(outcome) != canonical_json(ledger["trials"][index]):
                    raise ControlError("saved synthetic trial does not match deterministic replay")
            else:
                ledger["trials"].append(outcome)
                fresh += 1
                record(directory, STATE, ledger)
            processed += 1
            if outcome.get("restored") is not True:
                status = "BLOCKED_UNRESTORED"
                stop_reason = "prior_state_lost"
                break
            earned = score(outcome, spec["objective"], spec.get("minimum_throughput", 0))
            if index == 0 and earned is None:
                status = "BLOCKED_BASELINE"
                stop_reason = "baseline_did_not_meet_objective_constraints"
                break
            if earned is not None and (best is None or earned > best + abs(best) * 0.002):
                winner, best = proposed, earned
        if stored > processed:
            raise ControlError("saved synthetic ledger extends beyond the search stopping point")
        return {**ledger, "status": status, "stop_reason": stop_reason,
                "selection": winner if best is not None else None,
                "score": best, "objective": spec["objective"],
                "profile_export": None if best is None or status != "COMPLETE" else {
                    "settings": winner, "hardware": "synthetic", "certification_status": "NOT_RUN",
                    "fingerprint": backend.identity,
                }}
