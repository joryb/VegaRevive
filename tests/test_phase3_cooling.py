"""No physical cooling controller or GPU is used."""

import unittest

from control.cooling_supervisor import CoolingPolicy, CoolingSupervisor, Reading, SimulatedFan
from control.sysfs import ControlError


def synthetic_device():
    fan = SimulatedFan()
    policy = CoolingPolicy(sensor_limits=(("temp1_input", 75_000), ("temp3_input", 80_000)),
                           curve=((25_000, 40), (10_000, 70), (3_000, 95), (0, 100)),
                           minimum_rpm=1000, maximum_age_s=4, heartbeat_s=3,
                           hysteresis_mC=2000, recovery_samples=2)
    return fan, CoolingSupervisor(policy, fan)


def sample(supervisor, fan, now, edge=45_000, hbm=50_000, rpm=1500, recorded_at=None):
    stamp = now if recorded_at is None else recorded_at
    fan.tach = None if rpm is None else Reading(rpm, stamp)
    values = {"temp1_input": Reading(edge, stamp)}
    if hbm is not None:
        values["temp3_input"] = Reading(hbm, stamp)
    return supervisor.tick(now, values)


class TestCoolingSupervisor(unittest.TestCase):
    def test_independent_cards_qualify_after_two_fresh_samples(self):
        fan_a, a = synthetic_device()
        fan_b, b = synthetic_device()
        self.assertFalse(a.permits_work(0))
        self.assertFalse(sample(a, fan_a, 0)["permits_work"])
        self.assertFalse(sample(a, fan_a, 1, recorded_at=0)["permits_work"])
        self.assertTrue(sample(a, fan_a, 2)["permits_work"])
        self.assertTrue(a.permits_work(5))
        self.assertFalse(a.permits_work(5.1))
        self.assertFalse(sample(a, fan_a, 5.2)["permits_work"])
        self.assertFalse(sample(b, fan_b, 2, rpm=None)["permits_work"])

    def test_thermal_ceiling_stale_and_missing_sensors_force_max_and_recovery(self):
        fan, supervisor = synthetic_device()
        sample(supervisor, fan, 0)
        self.assertTrue(sample(supervisor, fan, 1)["permits_work"])
        hot = sample(supervisor, fan, 2, hbm=80_000)
        self.assertTrue(hot["suspend_workload"])
        self.assertEqual(hot["confirmed_duty_percent"], 100)
        self.assertIn("temp3_input reached its thermal ceiling", hot["reasons"])
        missing = sample(supervisor, fan, 3, hbm=None)
        self.assertIn("missing or stale temp3_input", missing["reasons"])
        self.assertFalse(sample(supervisor, fan, 8, recorded_at=3)["permits_work"])
        self.assertFalse(sample(supervisor, fan, 9)["permits_work"])
        self.assertTrue(sample(supervisor, fan, 10)["permits_work"])

    def test_fan_hysteresis_connection_and_ignored_command(self):
        fan, supervisor = synthetic_device()
        sample(supervisor, fan, 0, edge=52_000)
        self.assertEqual(sample(supervisor, fan, 1, edge=49_000)["confirmed_duty_percent"], 70)
        self.assertEqual(sample(supervisor, fan, 2, edge=47_500)["confirmed_duty_percent"], 40)
        fan.fault = "ignore"
        ignored = sample(supervisor, fan, 3, edge=70_000)
        self.assertIsNone(ignored["confirmed_duty_percent"])
        self.assertEqual(ignored["requested_duty_percent"], 100)
        self.assertTrue(ignored["suspend_workload"])
        fan.fault = "connection"
        disconnected = sample(supervisor, fan, 4)
        self.assertTrue(disconnected["suspend_workload"])
        self.assertIn("fan controller tachometer request failed", disconnected["reasons"])

    def test_bad_timestamps_invalidate_previous_admission(self):
        fan, supervisor = synthetic_device()
        sample(supervisor, fan, 0)
        sample(supervisor, fan, 1)
        self.assertTrue(supervisor.permits_work(1))
        with self.assertRaisesRegex(ControlError, "increasing"):
            sample(supervisor, fan, 1)
        self.assertFalse(supervisor.permits_work(1))
        self.assertFalse(sample(supervisor, fan, 2, recorded_at=3)["permits_work"])
