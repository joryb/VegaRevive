"""External fan supervision state machine with a deterministic simulator."""

from dataclasses import dataclass
import re
from typing import Protocol

from .stability import finite
from .sysfs import ControlError


@dataclass(frozen=True)
class Reading:
    value: int
    time_s: float

    def is_fresh(self, now, max_age):
        return type(self.value) is int and finite(self.time_s) and 0 <= self.time_s <= now <= self.time_s + max_age


class FanController(Protocol):
    def read_tach(self) -> Reading | None: ...
    def set_duty(self, percent: int) -> int: ...


class SimulatedFan:
    def __init__(self):
        self.tach = None
        self.duty = 100
        self.fault = None

    def read_tach(self):
        if self.fault == "connection":
            raise OSError("simulated fan controller connection failed")
        return self.tach

    def set_duty(self, percent):
        if self.fault == "connection":
            raise OSError("simulated fan controller connection failed")
        if self.fault != "ignore":
            self.duty = percent
        return self.duty


@dataclass(frozen=True)
class CoolingPolicy:
    sensor_limits: tuple[tuple[str, int], ...]
    # Temperature headroom (millidegrees C) to percent duty, largest headroom first.
    curve: tuple[tuple[int, int], ...]
    minimum_rpm: int
    maximum_age_s: float
    heartbeat_s: float
    hysteresis_mC: int
    recovery_samples: int

    def __post_init__(self):
        if not self.sensor_limits or len({name for name, _ in self.sensor_limits}) != len(self.sensor_limits):
            raise ControlError("cooling policy requires distinct sensors")
        for name, limit in self.sensor_limits:
            if (not isinstance(name, str) or not re.fullmatch(r"temp[0-9]{1,2}_input", name) or
                    type(limit) is not int or not 0 < limit <= 90_000):
                raise ControlError("invalid cooling sensor or ceiling")
        if (not self.curve or self.curve[-1] != (0, 100) or
                any(type(margin) is not int or not 0 <= margin <= 90_000 or
                    type(duty) is not int or not 1 <= duty <= 100 for margin, duty in self.curve) or
                any(one[0] <= two[0] or one[1] > two[1] for one, two in zip(self.curve, self.curve[1:]))):
            raise ControlError("expected a monotonic external fan curve ending at zero headroom and full duty")
        if (not finite(self.maximum_age_s) or not 0 < self.maximum_age_s <= 30 or
                not finite(self.heartbeat_s) or not 0 < self.heartbeat_s <= self.maximum_age_s or
                type(self.minimum_rpm) is not int or self.minimum_rpm <= 0 or
                type(self.hysteresis_mC) is not int or not 0 <= self.hysteresis_mC <= 20_000 or
                type(self.recovery_samples) is not int or not 1 <= self.recovery_samples <= 20):
            raise ControlError("invalid cooling freshness, recovery or tachometer limit")

    def duty_at(self, headroom):
        for margin, duty in self.curve:
            if headroom >= margin:
                return duty
        return 100


class CoolingSupervisor:
    """Authorize work only while verified cooling samples and a heartbeat are fresh."""

    def __init__(self, policy: CoolingPolicy, controller: FanController):
        self.policy = policy
        self.controller = controller
        self.last_tick = None
        self.recovery_stamps = None
        self.healthy_samples = 0
        self.fresh_until = None
        self.duty = 100
        self.previous_state = None

    def permits_work(self, now):
        return (self.fresh_until is not None and finite(now) and self.last_tick <= now <= self.fresh_until and
                self.healthy_samples >= self.policy.recovery_samples)

    def tick(self, now, temperatures):
        if not finite(now) or now < 0 or (self.last_tick is not None and now <= self.last_tick):
            self.healthy_samples = 0
            self.fresh_until = None
            self.recovery_stamps = None
            self._write(100)
            raise ControlError("cooling supervisor requires an increasing monotonic clock")
        if self.fresh_until is not None and now > self.fresh_until:
            self.healthy_samples = 0
            self.recovery_stamps = None
        self.last_tick = now
        policy = self.policy
        reasons, headroom, age_stamps = [], [], []
        for name, limit in policy.sensor_limits:
            reading = temperatures.get(name) if isinstance(temperatures, dict) else None
            if not isinstance(reading, Reading) or not reading.is_fresh(now, policy.maximum_age_s) or reading.value <= 0:
                reasons.append(f"missing or stale {name}")
                continue
            headroom.append(limit - reading.value)
            age_stamps.append(reading.time_s)
            if reading.value >= limit:
                reasons.append(f"{name} reached its thermal ceiling")
        try:
            tach = self.controller.read_tach()
            if not isinstance(tach, Reading) or not tach.is_fresh(now, policy.maximum_age_s) or tach.value < policy.minimum_rpm:
                reasons.append("tachometer missing, stale or below minimum")
            else:
                age_stamps.append(tach.time_s)
        except (ControlError, OSError):
            reasons.append("fan controller tachometer request failed")

        if reasons:
            requested = 100
        else:
            requested = policy.duty_at(min(headroom))
            if requested < self.duty:
                requested = policy.duty_at(min(headroom) - policy.hysteresis_mC)
        applied = self._write(requested)
        if applied is None:
            reasons.append("fan controller did not confirm requested duty")
            requested = 100
            applied = self._write(requested)

        if reasons:
            self.healthy_samples = 0
            self.recovery_stamps = None
            self.fresh_until = None
        else:
            oldest = min(age_stamps)
            if self.recovery_stamps is None or all(now > before for now, before in zip(age_stamps, self.recovery_stamps)):
                self.healthy_samples = min(self.healthy_samples + 1, policy.recovery_samples)
                self.recovery_stamps = age_stamps
            self.fresh_until = min(now + policy.heartbeat_s, oldest + policy.maximum_age_s)
        allowed = self.permits_work(now)
        state = (allowed, applied, tuple(reasons))
        changed = self.previous_state != state
        self.previous_state = state
        return {"time_s": now, "permits_work": allowed, "suspend_workload": not allowed,
                "reasons": reasons or ([] if allowed else ["waiting for fresh recovery samples"]),
                "requested_duty_percent": requested, "confirmed_duty_percent": applied,
                "healthy_samples": self.healthy_samples, "expires_at_s": self.fresh_until, "changed": changed}

    def _write(self, requested):
        try:
            applied = self.controller.set_duty(requested)
        except (ControlError, OSError):
            return None
        if type(applied) is not int or applied != requested:
            return None
        self.duty = applied
        return applied
