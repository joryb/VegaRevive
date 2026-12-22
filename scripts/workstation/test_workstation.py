"""Non-privileged tests for the workstation installer."""

import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import workstation as w


class InstallerTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)
        self.pci = self.base / "bus/pci/devices"
        self.put(
            self.base / "class/dmi/id",
            board_vendor="ASUSTeK COMPUTER INC.",
            board_name="X99-A",
            bios_version="3801",
        )
        self.put(self.pci / "0000:07:00.0", vendor="0x10de", device="0x1287", boot_vga="1")
        for slot, (rev, bios, cap) in w.CARDS.items():
            card = self.pci / f"0000:{slot}:00.0"
            self.put(
                card,
                vendor="0x1002",
                device="0x6860",
                revision=rev,
                subsystem_vendor="0x1002",
                subsystem_device="0x0c35",
                vbios_version=bios,
            )
            self.put(card / "hwmon/hwmon1", power1_cap=str(cap * 1000000))

    def put(self, path, **fields):
        path.mkdir(parents=True, exist_ok=True)
        for name, value in fields.items():
            (path / name).write_text(value)

    def test_identity(self):
        self.assertEqual(w.hardware(self.base), [])
        self.put(self.pci / "0000:03:00.0", revision="0x00")
        self.assertTrue(w.hardware(self.base))

    def test_wrong_firmware_and_cap(self):
        self.put(self.pci / "0000:06:00.0", vbios_version="other")
        self.put(self.pci / "0000:03:00.0/hwmon/hwmon1", power1_cap="150000000")
        self.assertEqual(len(w.hardware(self.base)), 2)

    def test_recovery_display_required(self):
        self.put(self.pci / "0000:07:00.0", boot_vga="0")
        self.assertTrue(w.hardware(self.base))

    def test_boot(self):
        with self.assertRaises(RuntimeError):
            w.grub("not-a-uuid")
        data = w.grub("00000000-0000-0000-0000-000000000000")
        self.assertEqual(data.count("menuentry "), 2)
        self.assertEqual(data.count("acpi_enforce_resources=lax"), 1)
        self.assertNotIn("REPLACE_WITH", data)

    def test_existing_files(self):
        source = self.base / "source"
        target = self.base / "target"
        source.write_text("new")
        self.assertEqual(w.changes({target: source}), {target: source})
        target.write_text("old")
        with self.assertRaises(RuntimeError):
            w.changes({target: source})
        self.assertEqual(target.read_text(), "old")
        target.write_text("new")
        self.assertEqual(w.changes({target: source}), {})

    def test_corrupt_download(self):
        self.put(self.base, archive="bad")
        with self.assertRaises(RuntimeError):
            w.obtain(self.base, "archive", "0" * 64, "https://unused.invalid")

    def test_failed_host_install_rolls_back(self):
        a, b = self.base / "a", self.base / "b"
        with (
            patch.object(w, "output", return_value="enabled"),
            patch.object(w, "run", side_effect=[None, OSError]),
            patch.object(w.subprocess, "run") as cleanup,
        ):
            with self.assertRaises(OSError):
                w.system_install({a: a, b: b})
            cleanup.assert_any_call(["sudo", "rm", "-f", "--", a])
            self.assertEqual(cleanup.call_count, 2)

    def test_manifest(self):
        self.assertEqual(len(list(w.assets())), 6)
        self.assertEqual(len([f for f in w.assets() if f[0].endswith(".gguf")]), 4)
        self.assertTrue(all(src.is_file() for src, _ in w.app_files()))
