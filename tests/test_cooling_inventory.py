import tempfile
import unittest
from pathlib import Path

from control.cooling import advisory, fan_inventory


class TestFanInventory(unittest.TestCase):
    def test_external_wiring_does_not_verify_rpm(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for i, chip in enumerate(("amdgpu", "amdgpu", "nct6775")):
                path = root / f"hwmon{i}"
                path.mkdir()
                (path / "name").write_text(chip)
                (path / "fan1_input").write_text("1200" if i == 2 else "0")
            (root / "hwmon0/device").symlink_to(root / "0000:03:00.0")
            (path / "fan1_label").write_text("CHA_FAN1")
            (path / "fan2_input").write_text("bad")
            report = fan_inventory(root, 5, ["motherboard", "psu"], True)
            self.assertEqual(report["operator_report"]["external_fans"], 5)
            self.assertEqual(report["operator_report"]["motherboard_setting"], "maximum")
            self.assertEqual(report["onboard_gpu_inputs"][0]["bdf"], "0000:03:00.0")
            self.assertEqual([s["rpm"] for s in report["onboard_gpu_inputs"]], [0, 0])
            self.assertEqual([s["rpm"] for s in report["unassigned_inputs"]], [1200, None])
            self.assertFalse(report["external_rpm_verified"])
            self.assertEqual(advisory({"edge": 30000}, {"edge": 70000}, None, 500)["action"],
                             "suspend_workload")

    def test_no_inputs_and_invalid_declarations(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.assertEqual(fan_inventory(root, 1, ["psu"])["unassigned_inputs"], [])
            for args in [(0, ["psu"]), (1, []), (1, ["other"]), (1, ["psu"], True)]:
                with self.assertRaises(ValueError):
                    fan_inventory(root, *args)
