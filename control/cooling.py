"""Conservative read-only policy for external cooling supervision."""


def advisory(temperatures, limits, fan_rpm, minimum_rpm, warning_margin=5000):
    if not limits or minimum_rpm <= 0 or warning_margin <= 0:
        raise ValueError("explicit thermal and tachometer limits required")
    if type(fan_rpm) is not int or fan_rpm < minimum_rpm:
        return {"action": "suspend_workload", "reason": "tachometer below floor or unavailable"}
    for name, limit in limits.items():
        actual = temperatures.get(name)
        if type(actual) is not int or actual <= 0 or actual >= limit:
            return {"action": "suspend_workload", "reason": f"missing or hot sensor: {name}"}
    if any(temperatures[name] + warning_margin >= limit for name, limit in limits.items()):
        return {"action": "request_max_external_cooling", "reason": "thermal headroom below margin"}
    return {"action": "continue", "reason": "observed sensors and tachometer within envelope"}
