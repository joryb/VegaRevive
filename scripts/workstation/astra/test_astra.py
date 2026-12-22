import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import fan
import settings as s

LIMITS = (
    [[0, 110000000, 110000000], [0, 260000000, 260000000]],
    [[300, 991, 1500], [852, 1269, 1500]],
    34,
)


class Tests(unittest.TestCase):
    def test_limits(self):
        for j, v in [
            (0, 111),
            (2, 261),
            (1, 1501),
            (3, 1600),
            (4, 34),
            (4, 101),
            (5, 101),
            (5, 33),
            (6, 2),
            (0, 0),
            (2, -1),
        ]:
            proposed = list(s.DEFAULTS)
            proposed[j] = v
            with self.assertRaises(ValueError):
                s.validate(proposed, *LIMITS)
        s.validate((100, 991, 230, 1269, 60, 90, 0), *LIMITS)
        s.validate(s.DEFAULTS, *LIMITS)

    def test_rollback(self):
        vals = list(s.DEFAULTS)

        def change(i, n):
            vals[i] = n
            if i == 3 and n == 1269:
                raise OSError("rejected")

        with patch.object(s, "change", change):
            with self.assertRaises(OSError):
                s.transaction(s.DEFAULTS, (100, 991, 200, 1269, 55, 95, 0))
        self.assertEqual(tuple(vals), s.DEFAULTS)

    def test_hw(self):
        with (
            tempfile.TemporaryDirectory() as tmp,
            patch.object(s, "STATE", Path(tmp)),
            patch.object(s, "device", return_value=Path(tmp)),
            patch.object(s, "hw", return_value=Path(tmp)),
            patch.object(s, "clocks", return_value=[300, 560, 775, 991, 1138, 1269, 1350, 1500]),
        ):
            s.change(0, 99)
            self.assertEqual(s.number(Path(tmp) / "power1_cap"), 99000000)
            s.change(1, 991)
            self.assertEqual(s.read(Path(tmp) / "pp_dpm_sclk"), "0 1 2 3")
            s.change(1, 0)
            self.assertEqual(s.read(Path(tmp) / "power_dpm_force_performance_level"), "auto")
            s.change(4, 82)
            self.assertEqual(s.number(Path(tmp) / "floor"), 82)

    def test_failsafe(self):
        self.assertEqual(
            [fan.duty(t) for t in [20, 30, 40, 50, 60, 65, 90]], [35, 35, 45, 60, 80, 100, 100]
        )
        with patch.object(Path, "read_text", return_value="22"):
            with self.assertRaises(ValueError):
                fan.minimum()

    def test_busy(self):
        with (
            patch.object(s, "STATE", Path(tempfile.mkdtemp())),
            patch.object(s.os, "geteuid", return_value=0),
            patch.object(s, "inspect", return_value=LIMITS),
            patch.object(s, "snapshot", return_value=s.DEFAULTS),
            patch.object(s, "server_running", return_value=True),
            patch.object(
                s.sys, "argv", ["settings"] + list(map(str, s.DEFAULTS + (97, 0, 260, 0, 35, 100, 1)))
            ),
            patch.object(s, "transaction") as change,
        ):
            with (
                patch.object(
                    Path, "stat", return_value=type("St", (), dict(st_uid=0, st_mode=0o40755))()
                ),
                patch.object(Path, "is_symlink", return_value=False),
            ):
                with self.assertRaisesRegex(ValueError, "Stop Qwen"):
                    s.main()
            change.assert_not_called()


if __name__ == "__main__":
    unittest.main()
