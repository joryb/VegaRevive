import binascii
import hashlib
import io
from importlib import import_module
import json
from pathlib import Path
import struct
import tempfile
import unittest

from inference.llama_lab import LOCK, acquire_model, checked_tokens, select_vulkan_device
from rocm.lab import (HERE, LabError, acquire_deb, gfx900_elf, use_workspace,
                      validate_device_record, validate_lock, verify_file)
from rocm.torch_lab import inspect_pack, load_lock


class ComputeLabTests(unittest.TestCase):
    def test_package_lock_contains_native_hip_dependencies(self):
        lock = json.loads((HERE / "noble-hip-lock.json").read_text())
        profiles, packages = validate_lock(lock)
        self.assertIn("clang-tools-17", profiles["hip"])
        self.assertIn("librocblas0", profiles["blas"])
        self.assertIn("librocsolver0", profiles["hipblas"])
        self.assertIn("libhipblas0", profiles["hipblas"])
        self.assertEqual(packages["libamdhip64-5"]["version"], "5.7.1-3")
        lock["profiles"]["hip"].append("clang-tools-17")
        with self.assertRaisesRegex(LabError, "duplicated"):
            validate_lock(lock)

    def test_hash_size_and_offline_checks(self):
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp)
            fixture = b"dummy archive"
            record = {"bytes": len(fixture), "sha256": hashlib.sha256(fixture).hexdigest()}
            archive = work / f"fixture-{record['sha256']}.deb"
            with self.assertRaisesRegex(LabError, "offline cache"):
                acquire_deb(work, "fixture", record, True, work / "build.log")
            archive.write_bytes(fixture)
            self.assertEqual(acquire_deb(work, "fixture", record, True, work / "build.log"), archive)
            archive.write_bytes(b"wrong archive")
            with self.assertRaisesRegex(LabError, "SHA-256 mismatch"):
                verify_file(archive, record)
            symlink = work / "link"
            symlink.symlink_to(archive)
            with self.assertRaisesRegex(LabError, "invalid size or file type"):
                verify_file(symlink, record)

    def test_workspace_lock_and_drop_unmarked(self):
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp) / "lab"
            with use_workspace(work, create=True) as checked:
                self.assertEqual(checked, work)
                with self.assertRaisesRegex(LabError, "already in use"):
                    with use_workspace(work):
                        self.fail("second operation acquired the workspace")
            with self.assertRaisesRegex(LabError, "workspace must be new and empty"):
                with use_workspace(Path(tmp), create=True):
                    self.fail("used a populated non-lab workspace")

    def test_architecture_rejects_wrong_target_type_and_abi(self):
        header = bytearray(64)
        header[:9] = binascii.unhexlify("7f454c460201014002")
        struct.pack_into("<HH", header, 16, 3, 224)
        struct.pack_into("<I", header, 48, 0x12C)
        with tempfile.TemporaryDirectory() as tmp:
            obj = Path(tmp) / "codeobject"
            obj.write_bytes(header)
            self.assertEqual(gfx900_elf(obj)["flags"], "0x12c")
            for offset, bad in [(16, 1), (18, 62), (48, 0x40), (7, 0)]:
                corrupted = header[:]
                corrupted[offset] = bad
                obj.write_bytes(corrupted)
                with self.assertRaisesRegex(LabError, "linked gfx900 HSA"):
                    gfx900_elf(obj)

    def test_numerical_evidence_requires_gpu_identity_and_blas(self):
        row = {"status": "PASS", "architecture": "gfx900", "device_index": 1, "checked_elements": 1048576,
               "bdf": "0000:03:00.0", "rocblas_sgemm": "PASS"}
        validate_device_record([row], 1, "0000:03:00.0", True)
        with self.assertRaises(LabError):
            validate_device_record([row], 0, "0000:03:00.0", True)
        with self.assertRaises(LabError):
            validate_device_record([row], 1, "0000:04:00.0", True)
        with self.assertRaises(LabError):
            validate_device_record([row], 1, "0000:03:00.0", False)
        with self.assertRaises(LabError):
            validate_device_record([row], 1, "0000:03:00.0", True, with_hipblas=True)
        validate_device_record([{**row, "hipblas_sgemm": "PASS"}],
                               1, "0000:03:00.0", True, with_hipblas=True)

    def test_torch_lock_and_native_kpack_first_frame(self):
        candidate = {row["name"]: row for row in load_lock()["packages"]}
        self.assertEqual(candidate["torch"]["version"], candidate["amd-torch-device-gfx900"]["version"])
        self.assertIn("rocm-sdk-device-gfx900", candidate)
        elf = bytearray(64)
        elf[:9] = binascii.unhexlify("7f454c460201014004")
        struct.pack_into("<HH", elf, 16, 3, 224)
        struct.pack_into("<I", elf, 48, 0x12C)

        def pack(payload):
            # Single segment Zstandard frame with one last raw block.
            frame = b"\x28\xb5\x2f\xfd\x20\x40\x01\x02\x00" + payload
            toc = 72 + len(frame)
            return struct.pack("<4sIQ48xII", b"KPAK", 1, toc, 1, len(frame)) + frame + b"\x80"

        raw = pack(elf)
        self.assertEqual(inspect_pack(io.BytesIO(raw), len(raw), "test")["elf"]["flags"], "0x12c")
        with self.assertRaisesRegex(LabError, "KPAK layout"):
            inspect_pack(io.BytesIO(raw), len(raw) - 1, "truncated")
        struct.pack_into("<I", elf, 48, 0x12F)
        changed = pack(elf)
        with self.assertRaisesRegex(LabError, "gfx900"):
            inspect_pack(io.BytesIO(changed), len(changed), "wrong target")

    def test_pinned_inference_tokens_must_match_both_repeats(self):
        lock = json.loads(LOCK.read_text())
        expected = lock["expected_tokens"]["F32"]
        self.assertEqual(checked_tokens(expected, expected, expected), expected)
        for actual in (expected[:-1], [0] * len(expected), [False] * len(expected)):
            with self.assertRaises(LabError):
                checked_tokens(actual, actual, expected)
        with self.assertRaises(LabError):
            checked_tokens(expected, expected[::-1], expected)
        with tempfile.TemporaryDirectory() as tmp, self.assertRaisesRegex(LabError, "offline model"):
            acquire_model(Path(tmp), lock["model"], offline=True)

    def test_vulkan_selection_requires_unique_exact_bdf(self):
        rows = "Vulkan0\t0000:03:00.0\t100\t200\nVulkan1\t-\t300\t400\n"
        match = select_vulkan_device(rows, "0000:03:00.0")
        self.assertEqual(match, {"name": "Vulkan0", "bdf": "0000:03:00.0", "free_bytes": 100, "total_bytes": 200})
        for duplicate_or_missing in (rows + rows, "", rows[rows.index("\n") + 1:]):
            with self.assertRaisesRegex(LabError, "expected one"):
                select_vulkan_device(duplicate_or_missing, "0000:03:00.0")
        with self.assertRaises(LabError):
            select_vulkan_device(rows, "03:00.0")

    def test_video_budget_refuses_oversubscribed_card_even_with_aggregate_space(self):
        plan = import_module("video-generation.budget").plan
        card = {"capacity_mib": 16384, "weights_mib": 14500, "activation_peak_mib": 3000,
                "workspace_mib": 700, "reserve_mib": 1024}
        host = {"capacity_mib": 32768, "weights_mib": 5000, "activation_peak_mib": 4000,
                "workspace_mib": 700, "reserve_mib": 4096}
        layout = {"cards": {"gpu-a": card, "gpu-b": {**card, "weights_mib": 100}}, "host": host}
        result = plan(layout)
        self.assertEqual(result["aggregate_card_capacity_mib"], 32768)
        self.assertEqual(result["status"], "BUDGET_EXCEEDED")
        self.assertEqual(result["gpu_execution"], "NOT_RUN")
        layout["cards"]["gpu-a"]["weights_mib"] = 11000
        self.assertEqual(plan(layout)["status"], "BUDGET_FITS")


if __name__ == "__main__":
    unittest.main()
