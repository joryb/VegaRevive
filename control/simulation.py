"""Deterministic GPU behavior used to test optimization, never for certification."""

import re
from .sysfs import ControlError

LIMITS = {
    # Simulator parameters are not measured limits or suggested hardware settings.
    "core_MHz": (600, 1500, 50),
    "memory_MHz": (400, 1000, 25),
    "soc_MHz": (450, 1100, 25),
    "voltage_mV": (750, 1100, 25),
    "cap_W": (70, 170, 5),
}
BASELINE = {"core_MHz": 1100, "memory_MHz": 875, "soc_MHz": 950, "voltage_mV": 950, "cap_W": 150}
FAULTS = {None, "ignore", "disappear", "reset", "incorrect", "thermal", "cooling", "timeout"}
WORKLOADS = ("compute", "memory", "inference")


class SyntheticGPU:
    def __init__(self, identity, baseline=None):
        if not isinstance(identity, str) or not re.fullmatch(r"[a-zA-Z0-9_-]{1,40}", identity):
            raise ControlError("expected a synthetic GPU name")
        self.identity = f"simulation:{identity}"
        starting = BASELINE if baseline is None else baseline
        self.validate(starting)
        self.state = starting.copy()
        self.available = True
        self.generation = 0

    @staticmethod
    def validate(settings):
        if not isinstance(settings, dict) or set(settings) != set(LIMITS):
            raise ControlError("simulation requires an exact simulator parameter setting")
        for name, value in settings.items():
            lower, upper, _ = LIMITS[name]
            if type(value) is not int or not lower <= value <= upper:
                raise ControlError(f"synthetic {name} outside simulation bounds")

    def transaction(self, requested, workload, repeats, fault=None):
        self.validate(requested)
        fault_valid = fault is None or isinstance(fault, str) and fault in FAULTS
        if not fault_valid or type(repeats) is not int or not 3 <= repeats <= 9:
            raise ControlError("unsupported simulated fault or repeat count")
        if workload not in WORKLOADS:
            raise ControlError("unknown synthetic workload")
        before = self.state.copy()
        generation = self.generation
        result = {"hardware": "synthetic", "fingerprint": self.identity, "before": before,
                  "requested": requested.copy(), "samples": [], "status": "FAIL"}
        try:
            if not self.available:
                raise ControlError("synthetic device is unavailable")
            if fault != "ignore":
                self.state = requested.copy()
            if requested != self.state or fault == "ignore":
                raise ControlError("ignored setting")
            result["readback"] = self.state.copy()
            if fault == "disappear":
                self.available = False
                raise ControlError("device disappeared")
            if fault == "reset":
                self.generation += 1
                self.state = dict(BASELINE)
                raise ControlError("GPU reset invalidated previous device generation")
            if fault == "timeout":
                raise ControlError("workload timeout")
            for i in range(repeats):
                sample = self.measure(workload, i, fault)
                result["samples"].append(sample)
                if not sample["cooling_ok"] or not sample["correct"] or sample["temperature_C"] >= 82:
                    raise ControlError("cooling, temperature or numerical correctness gate failed")
            result["status"] = "PASS"
        except ControlError as exc:
            result["error"] = str(exc)
        finally:
            # A reset/disappearance cannot certify restoration of the prior identity.
            if self.available and self.generation == generation:
                self.state = before
                result["restored"] = self.state == before
            else:
                result["restored"] = False
        return result

    def measure(self, workload, iteration, fault):
        f = self.state
        core, memory, soc, volts, cap = (f[k] for k in LIMITS)
        scale = core / 1100
        memory_scale = min(memory / 875, soc / 875)
        request_W = 25 + 86 * scale * (volts / 950)**2 + 18 * memory / 875 + 5 * soc / 950
        watts = min(cap, request_W)
        ratio = min(1.0, max(0.0, (watts - 30) / (request_W - 30)))
        temperature = 30.0 + watts * 0.30
        if fault == "thermal":
            temperature = 95.0
        thermal_factor = min(1.0, max(0.0, (90 - temperature) / 10))
        throttle = ratio * thermal_factor
        clock_result = core * throttle
        base = {"compute": 100 * scale, "memory": 120 * memory_scale, "inference": 90 * min(scale, memory_scale)}
        factor = (1 - 0.003 * (iteration % 3)) * throttle
        throughput = base[workload] * factor
        return {"power_W": watts, "temperature_C": temperature, "throughput": throughput,
                "latency_ms": 1000 / max(throughput, 0.01),
                "memory_bandwidth": 200 * memory_scale * factor,
                "effective_core_MHz": clock_result, "power_throttled": ratio < 1,
                "effective_memory_MHz": min(memory, soc) * throttle,
                "effective_soc_MHz": soc * throttle,
                "thermal_throttled": thermal_factor < 1,
                "correct": fault != "incorrect" and volts >= 720 + core // 5 + max(0, memory - 900) // 4,
                "cooling_ok": fault != "cooling"}
