"""Portable Phase 4 regression tests and optional isolated PyTorch numerical tests."""

import hashlib
from importlib import import_module
import io
import json
from pathlib import Path
import struct
import sys
import tarfile
import tempfile
import unittest
from unittest.mock import patch

from compute.operators import capabilities, run, select
from control.sysfs import ControlError
from firmware.parser import RomError
from firmware.display_routes import inspect
from firmware.smu_runtime import decode
from rocm.inventory import LabError, elf_code_object, exact_read, inspect_kpack, paired_code_objects
from sdk import bundle
from validation.qualify import plan, probe, update_passes, validate_result
from validation.topology import choose

media = import_module("video-generation.planner")


class NativeInventoryTest(unittest.TestCase):
    def test_hsa_identity_requires_native_machine_abi_and_executable(self):
        raw = bytearray(64)
        raw[:9] = bytes.fromhex("7f454c460201014004")
        struct.pack_into("<HH", raw, 16, 3, 224)
        struct.pack_into("<I", raw, 48, 0x12c)
        self.assertTrue(elf_code_object(raw)["native_gfx900_hsa"])
        raw[7] = 0
        self.assertFalse(elf_code_object(raw)["native_gfx900_hsa"])
        with self.assertRaisesRegex(LabError, "truncated"):
            exact_read(io.BytesIO(b"cc"), 3)
        with self.assertRaisesRegex(LabError, "compressed Clang"):
            paired_code_objects(b"CCOB" + bytes(40))

    def test_kpack_declared_bound_cannot_overlap_table(self):
        raw = struct.pack("<4sIQ48xII", b"KPAK", 1, 80, 1, 500) + bytes(40)
        with self.assertRaisesRegex(LabError, "overlaps"):
            inspect_kpack(io.BytesIO(raw), len(raw))

    def test_smc_header_does_not_infer_checksum_trust(self):
        body = b"four"
        raw = struct.pack("<IIHHHHIIIII", 40, 36, 1, 0, 9, 0, 1, 4, 36, 0, 0x20000) + body
        row, payload = decode(raw)
        self.assertEqual(payload, body)
        self.assertEqual(row["fields"]["ucode_start_addr"]["offset"], 32)
        self.assertEqual(row["crc32"]["status"], "UNCONFIRMED_CHECKSUM_COVERAGE")
        with self.assertRaises(RomError):
            decode(raw[:-1])

    def test_display_references_require_a_consistent_device_mask(self):
        root = Path(__file__).resolve().parents[1] / "firmware/analysis/phase2"
        wx = json.loads((root / "wx9100.json").read_text())
        result = inspect(wx)
        self.assertEqual(sum(row["logical_connector"] for row in result["paths"]), 6)
        self.assertEqual(result["connector_covered_mask"], result["device_mask"])
        next(row for row in wx["atom"]["data_tables"]
             if row["name"] == "displayobjectinfo")["fields"]["supported_devices"]["value"] = 0
        with self.assertRaisesRegex(RomError, "device tag"):
            inspect(wx)


class DeploymentTest(unittest.TestCase):
    def test_package_reproducible_relocatable_and_stages_once(self):
        with tempfile.TemporaryDirectory() as root:
            directory = Path(root)
            example = directory / "README.md"
            example.write_text("synthetic fixture\n")
            source = ("f" * 40, {"docs/example.md": example})
            one, two = directory / "a.tar.gz", directory / "b.tar.gz"
            with patch("sdk.bundle.source_files", return_value=source):
                a, b = bundle.package(one), bundle.package(two)
            self.assertEqual(a["sha256"], b["sha256"])
            staged = directory / "checked"
            self.assertEqual(bundle.stage(one, staged)["status"], "STAGED_EXPERIMENTAL")
            self.assertEqual((staged / "docs/example.md").read_text(), example.read_text())
            with self.assertRaisesRegex(LabError, "new directory"):
                bundle.stage(one, staged)
            kept = staged / "user.txt"
            kept.write_text("private notes")
            bundle.uninstall(one, staged)
            self.assertTrue(kept.is_file())
            self.assertFalse((staged / "docs/example.md").exists())
            altered = directory / "modified"
            bundle.stage(one, altered)
            (altered / "docs/example.md").write_bytes(b"changed")
            self.assertEqual(bundle.uninstall(one, altered)["modified_members_preserved"], ["docs/example.md"])

    def test_reject_path_traversal_and_tampered_bytes(self):
        with tempfile.TemporaryDirectory() as root:
            path = Path(root) / "bad.tar.gz"
            with tarfile.open(path, "w:gz") as archive:
                bundle.add(archive, "../external", b"payload", 0o644)
            with self.assertRaisesRegex(LabError, "unsafe"):
                bundle.verify(path)
            with tarfile.open(path, "w:gz") as archive:
                bundle.add(archive, "sample.json", b"\n", 0o644)
                bad = {"schema": 1, "hardware_certification": "NOT_RUN",
                       "artifacts": [{"path": "sample.json", "bytes": 1, "mode": 0o644,
                                      "sha256": hashlib.sha256(b"bad").hexdigest()}]}
                bundle.add(archive, bundle.MANIFEST, json.dumps(bad).encode(), 0o644)
            with self.assertRaisesRegex(LabError, "does not match"):
                bundle.verify(path)

    def test_evidence_rejects_cpu_and_wrong_bdf(self):
        rows = {r["stage"]: r for r in plan({"A": {}})}
        self.assertEqual(rows["B"]["status"], "NOT_RUN")
        self.assertEqual(rows["C"]["status"], "BLOCKED")
        wanted = "0000:03:00.0"
        row = {"exit_code": 0, "result": {"status": "PASS", "checked_elements": 64,
                                        "backend": "vulkan-amd-explicit-pci", "bdf": wanted}}
        self.assertTrue(validate_result("E", row, wanted))
        self.assertFalse(validate_result("E", row, "0000:04:00.0"))
        self.assertFalse(validate_result("D", {"exit_code": 0, "result": {"status": "PASS",
                                            "scope": "cpu_torch_eager", "gpu_execution": "NOT_RUN"}}, wanted))
        passed = {key: {"status": "PASS"} for key in ("A", "B", "C", "D", "E", "F")}
        update_passes(passed, "B", {"status": "PASS", "reason": "new lab"})
        self.assertEqual(set(passed), {"A", "B", "E"})

    def test_topology_preserves_per_device_limits_and_explicit_host_path(self):
        devices = [{"bdf": f"0000:0{i}:00.0", "fingerprint": str(i), "root": "pci0000:00",
                    "numa_node": 0, "free_vram_bytes": 16, "link_width": 8} for i in range(1, 5)]
        job = {"gpus": 4, "per_gpu_bytes": [15] * 4, "host_free_bytes": 100,
               "host_staging_bytes": 30, "minimum_link_width": 4, "data_path": "host-mediated"}
        for count in range(1, 5):
            plan_job = {**job, "gpus": count, "per_gpu_bytes": [15] * count}
            self.assertEqual(len(choose(devices, plan_job)["assignment"]), count)
        self.assertEqual(choose(devices, {**job, "per_gpu_bytes": [17, 12, 12, 12]})["status"], "BLOCKED")
        self.assertEqual(choose(devices, {**job, "data_path": "p2p"})["status"], "BLOCKED")

    def test_monitor_abort_is_retained_and_subprocess_killed(self):
        samples = iter([{"temp": 42}])

        def fail_after_start():
            try:
                return next(samples)
            except StopIteration as exc:
                raise ControlError("tachometer lost") from exc
        row = probe([sys.executable, "-c", "import time; time.sleep(10)"], 5, fail_after_start)
        self.assertEqual(row["monitor_failure"], "tachometer lost")
        self.assertNotEqual(row["exit_code"], 0)


class OperatorTest(unittest.TestCase):
    def test_policy_never_silently_falls_back(self):
        self.assertEqual(select("silu", "cpu", allow_cpu=True), "cpu-eager")
        with self.assertRaises(ValueError):
            select("silu", "cpu", backend="rocm-eager", allow_cpu=True)
        with self.assertRaises(ValueError):
            select("silu", "cuda", experimental_gpu=True, architecture="gfx906")
        self.assertEqual(capabilities()["silu"]["native_gpu_execution"], "NOT_RUN")

    def test_isolated_torch_composition_and_edge_cases(self):
        try:
            import torch
        except ImportError:
            self.skipTest("isolated Torch candidate absent")
        torch.set_num_threads(1)
        x = torch.arange(16, dtype=torch.float16).reshape(4, 4).T
        self.assertFalse(x.is_contiguous())
        normalized, report = run("rms_norm", x, torch.ones(4, dtype=x.dtype), allow_cpu=True)
        activated, _ = run("silu", normalized, allow_cpu=True)
        expected = x.float() * torch.rsqrt(x.float().square().mean(-1, keepdim=True) + 1e-5)
        torch.testing.assert_close(activated, torch.nn.functional.silu(expected.half().float()).half())
        self.assertEqual(report["device"], "cpu")
        self.assertFalse(report["fallback"])
        q = torch.arange(16, dtype=torch.float32).reshape(1, 4, 2, 2) / 16
        k = q[:, :2]
        result, _ = run("causal_gqa", q, k, k, allow_cpu=True)
        self.assertEqual(tuple(result.shape), (1, 4, 2, 2))
        torch.testing.assert_close(result[:, :, 0], k[:, :, 0].repeat_interleave(2, dim=1))
        values, _ = run("softmax", torch.tensor([1000.0, -1000.0]), allow_cpu=True)
        self.assertEqual(values.tolist(), [1.0, 0.0])
        nan, _ = run("softmax", torch.tensor([float("nan"), 0.0]), allow_cpu=True)
        self.assertTrue(torch.isnan(nan).all())
        with self.assertRaisesRegex(ValueError, "dtype"):
            run("matmul", x, x.float(), allow_cpu=True)
        with patch("torch.matmul", side_effect=torch.OutOfMemoryError("test fixture")):
            with self.assertRaises(torch.OutOfMemoryError):
                run("matmul", x, x, allow_cpu=True)

    def test_estimate_keeps_individual_capacity_and_charges_attention(self):
        spec = {"precision": "float16",
                "geometry": {"width": 64, "height": 64, "frames": 8, "batch": 1, "attention_query_chunk": 32},
                "model": {"pixels_per_latent": 8, "frames_per_latent": 2, "heads": 2, "hidden_features": 16},
                "capacity_bytes": {"host": 2**30, "a": 10_000, "b": 2**30},
                "reserve_bytes": {"host": 0, "a": 0, "b": 0},
                "placements": [{"name": role, "role": role, "device": device, "weights_bytes": 1,
                                "host_copy_bytes": 1, "workspace_bytes": 1}
                               for role, device in (("text_encoder", "host"), ("transformer", "a"), ("vae", "b"))]}
        report = media.plan(spec)
        self.assertEqual(report["latent_tokens_per_sample"], 256)
        self.assertEqual(report["status"], "ESTIMATE_EXCEEDS")
        spec["placements"][1]["device"] = "b"
        self.assertEqual(media.plan(spec)["status"], "ESTIMATE_FITS")


if __name__ == "__main__":
    unittest.main()
