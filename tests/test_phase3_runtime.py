"""No live sysfs writes. All Phase 3 runtime tests use synthetic inputs."""

import hashlib
import json
import os
from pathlib import Path
import stat
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from control.admission import (
    check_owner, load_power_admission, protected_directory, review_record, strict_json,
)
from control.adapters import discover, od_points, plan
from control.optimizer import STATE as OPTIMIZER_STATE, optimize
from control.profiles import reviewed_profile
from control.simulation import BASELINE, SyntheticGPU
from control.sysfs import ControlError, Device, PCI_ROOT, whole_watt_cap
from control.trial import recover, run, valid_journal

BDF = "0000:03:00.0"
FINGERPRINT = "a" * 64
VBIOS = "b" * 64
POLICY = b'{"validation_status":"VERIFIED"}'


def approved_record():
    return {"schema_version": 1, "hardware": "physical", "operation": "lower-power-cap-trial",
            "validation_status": "VERIFIED", "bdf": BDF, "fingerprint": FINGERPRINT,
            "runtime_vbios_sha256": VBIOS, "spi_sha256": "c" * 64, "kernel_release": "test",
            "policy_sha256": hashlib.sha256(POLICY).hexdigest(), "workload_sha256": "d" * 64,
            "workload_uid": 1001}


def snapshot():
    values = {
        "pp_od_clk_voltage": "OD_SCLK:\n0: 500Mhz 800mV\n1: 1500Mhz 1050mV\n"
                            "OD_MCLK:\n0: 500Mhz 800mV\n1: 900Mhz 1000mV\n"
                            "OD_RANGE:\nSCLK: 500MHz 1600MHz\nMCLK: 500MHz 1000MHz\nVDDC: 800mV 1150mV",
        "pp_dpm_socclk": "0: 500MHz\n1: 750MHz *\n2: 900MHz\n3: 950MHz",
        "pp_power_profile_mode": "0 BOOTUP_DEFAULT*: 70 60 0 0\n5 COMPUTE : 30 60 0 6\n6 CUSTOM : 0 0 0 0",
        "power_dpm_force_performance_level": "auto",
    }
    return {"fingerprint": FINGERPRINT, "identity": {"driver": "amdgpu", "device": "0x6860", "bdf": BDF},
            "interfaces": {k: {"present": True, "writable": True, "text": v} for k, v in values.items()},
            "hwmon": {"hwmon4": {"power1_cap": "110000000", "power1_cap_min": "50000000",
                                "power1_cap_max": "120000000", "pwm1": "120", "pwm1_enable": "2"}}}


class TestAdmission(unittest.TestCase):
    def review(self, record, policy=POLICY, vbios=VBIOS):
        return review_record(record, policy, bdf=BDF, fingerprint=FINGERPRINT, kernel="test", vbios=vbios)

    def test_valid_claiming_json_alone_does_not_authorize_physical_write(self):
        device = Device(PCI_ROOT / BDF)
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "self-approved.json"
            path.write_bytes(POLICY)
            with (patch("control.admission.os.geteuid", return_value=0),
                  patch("control.admission.canonical_live_device", return_value=True),
                  patch("control.admission.protected_file", side_effect=FileNotFoundError) as read_authority):
                # Even with an administrator invoking it, the input is not an admission record.
                with self.assertRaises(FileNotFoundError):
                    load_power_admission(device, path)
                read_authority.assert_called_once_with(Path("/etc/vegarevive/admission") / f"{BDF}.json")
            with self.assertRaisesRegex(ControlError, "administrator record"):
                self.review(json.loads(POLICY))

    def test_approval_binds_device_runtime_rom_policy_and_nonroot_workload(self):
        record = approved_record()
        self.assertEqual(self.review(record).workload_uid, 1001)
        for bad in (dict(record, hardware="synthetic"), dict(record, bdf="0000:02:00.0"),
                    dict(record, workload_uid=0), dict(record, kernel_release="other"),
                    dict(record, policy_sha256="bad")):
            with self.subTest(bad=dict(bad)), self.assertRaises(ControlError):
                self.review(bad)
        with self.assertRaisesRegex(ControlError, "does not match"):
            self.review(record, POLICY + b" ")
        with self.assertRaisesRegex(ControlError, "does not match"):
            self.review(record, vbios="e" * 64)

    def test_symlink_hops_and_writable_policy_files_are_rejected(self):
        # Linux /proc/self is necessarily a symlink below root-controlled parents.
        with self.assertRaises(OSError), protected_directory(Path("/proc/self")):
            self.fail("symlink path was traversed")
        for mode, uid in ((stat.S_IFREG | 0o666, 0), (stat.S_IFREG | 0o644, 1000),
                          (stat.S_IFIFO | 0o600, 0)):
            with self.assertRaisesRegex(ControlError, "root-owned"):
                check_owner(SimpleNamespace(st_mode=mode, st_uid=uid), stat.S_ISREG, "policy")

    def test_duplicate_keys_and_malformed_recovery_are_rejected(self):
        with self.assertRaisesRegex(ControlError, "duplicate"):
            strict_json(b'{"min": 20, "min": 10}')
        with self.assertRaisesRegex(ControlError, "invalid JSON constant"):
            strict_json(b'{"min": 1e1000}')
        with self.assertRaisesRegex(ControlError, "invalid recovery journal"):
            valid_journal({"original_uW": 110000000, "requested_uW": True})
        with tempfile.TemporaryDirectory() as d:
            path = Path(d)
            journal = path / "pending.json"
            journal.write_text('{"old": 1}\n')
            with self.assertRaisesRegex(ControlError, "invalid recovery journal"):
                recover(Device(path / BDF), path)
            self.assertTrue(journal.exists())

    def test_synthetic_entry_point_refuses_real_sysfs_path(self):
        with self.assertRaisesRegex(ControlError, "cannot use the synthetic"):
            run(Device(PCI_ROOT / BDF), Path("/unreachable"), {}, 1, 0, 1)

    def test_untrusted_envelope_fifo_fails_without_blocking(self):
        with tempfile.TemporaryDirectory() as temporary:
            fifo = Path(temporary) / "untrusted-fifo"
            os.mkfifo(fifo)
            with (patch("control.admission.os.geteuid", return_value=0),
                  patch("control.admission.canonical_live_device", return_value=True),
                  self.assertRaisesRegex(ControlError, "regular input file")):
                load_power_admission(Device(PCI_ROOT / BDF), fifo)

    def test_self_report_cannot_become_verified_profile(self):
        with tempfile.TemporaryDirectory() as temporary:
            from control.stability import STAGES
            report = Path(temporary) / "self-report.json"
            report.write_text(json.dumps({"hardware": "physical", "fingerprint": FINGERPRINT,
                                          "firmware_sha256": VBIOS, "settings": {},
                                          "operator_reviewed": True, "stages": dict.fromkeys(STAGES, "PASS")}))
            profile = reviewed_profile(FINGERPRINT, "Factory", report)
            self.assertEqual(profile["validation_status"], "EXPERIMENTAL")
            self.assertEqual(profile["scope"], "offline_only")


class TestAdapters(unittest.TestCase):
    def test_sclk_plan_reinstates_old_row_and_mode(self):
        s = snapshot()
        request = {"domain": "sclk", "level": 1, "clock_MHz": 1400, "voltage_mV": 1000,
                   "expected": {"clock_MHz": 1500, "voltage_mV": 1050}}
        preview = plan(s, "voltage_frequency", request)
        self.assertEqual(preview["scope"], "offline_only")
        self.assertEqual([x["value"] for x in preview["steps"]], ["manual", "s 1 1400 1000", "c"])
        self.assertEqual([x["value"] for x in preview["rollback"]], ["s 1 1500 1050", "c", "auto"])
        self.assertEqual(plan(dict(reversed(list(s.items()))), "voltage_frequency", request), preview)

    def test_bad_od_range_and_original_and_revision_are_refused(self):
        request = {"domain": "mclk", "level": 1, "clock_MHz": 990, "voltage_mV": 1000,
                   "expected": {"clock_MHz": 850, "voltage_mV": 1000}}
        with self.assertRaisesRegex(ControlError, "original"):
            plan(snapshot(), "voltage_frequency", request)
        request["expected"]["clock_MHz"] = 900
        with self.assertRaisesRegex(ControlError, "outside"):
            plan(snapshot(), "voltage_frequency", dict(request, voltage_mV=1200))
        with self.assertRaisesRegex(ControlError, "ambiguous"):
            od_points("OD_SCLK:\n0: 500MHz\n0: 510MHz")

    def test_soc_preview_does_not_invent_previous_mask(self):
        preview = plan(snapshot(), "soc_states", {"minimum_state": 0, "maximum_state": 2})
        self.assertEqual(preview["steps"][-1], {"node": "pp_dpm_socclk", "value": "0 2"})
        self.assertFalse(preview["rollback_complete"])
        self.assertFalse(preview["checks"]["previous_range_available"])
        self.assertEqual(discover(snapshot())["soc_states"]["live_write"], "DISABLED")

    def test_presets_pwm_cap_and_powerplay_gates(self):
        self.assertEqual(plan(snapshot(), "fan_pwm", {"pwm": 200})["rollback"],
                         [{"node": "pwm1_enable", "value": "2"}])
        self.assertEqual(plan(snapshot(), "power_cap", {"microwatts": 80000000})["checks"]["cap_uW"], 80000000)
        self.assertEqual(plan(snapshot(), "power_profile", {"index": 5})["checks"]["active_profile"], 5)
        for name, request in (("power_profile", {"index": 6}), ("power_cap", {"microwatts": 120000000}),
                              ("fan_pwm", {"pwm": 256}), ("powerplay", {"raw": "deed"}),
                              ("power_cap", {"microwatts": 80000001}),
                              ("performance_level", {"mode": "profile_peak"})):
            with self.subTest(name=name), self.assertRaises(ControlError):
                plan(snapshot(), name, request)
        self.assertFalse(whole_watt_cap(5_000_000_000))

    def test_memory_od_couples_voltage_lookup_and_soc_states(self):
        request = {"domain": "mclk", "level": 1, "clock_MHz": 875, "voltage_mV": 1000,
                   "expected": {"clock_MHz": 900, "voltage_mV": 1000}}
        result = plan(snapshot(), "voltage_frequency", request)
        self.assertFalse(result["rollback_complete"])
        self.assertEqual(result["checks"]["dependent_state_requires_review"], ["VDDC lookup", "SoC dependency rows"])


class TestOptimizer(unittest.TestCase):
    @staticmethod
    def spec(**overrides):
        return {"gpu": "demo", "workload": "compute", "objective": "throughput",
                "axes": [{"name": "core_MHz", "step": 25}, {"name": "cap_W", "step": 5}],
                "rounds": 3, **overrides}

    def test_replay_matches_uninterrupted_search_and_never_certifies(self):
        spec = self.spec()
        with tempfile.TemporaryDirectory() as a, tempfile.TemporaryDirectory() as b:
            partial = optimize(spec, Path(a), max_new=4)
            self.assertEqual(partial["status"], "PAUSED")
            self.assertIsNone(partial["profile_export"])
            resumed = optimize(spec, Path(a), max_new=20)
            complete = optimize(spec, Path(b), max_new=20)
            self.assertEqual(resumed, complete)
            self.assertEqual(complete["status"], "COMPLETE")
            self.assertGreater(complete["selection"]["core_MHz"], BASELINE["core_MHz"])
            self.assertEqual(complete["profile_export"]["hardware"], "synthetic")
            self.assertEqual(complete["profile_export"]["certification_status"], "NOT_RUN")
            self.assertEqual((Path(a) / OPTIMIZER_STATE).read_bytes(), (Path(b) / OPTIMIZER_STATE).read_bytes())

    def test_objectives_and_no_improvement_or_invalid_baseline(self):
        for objective in ("throughput", "efficiency", "memory_bandwidth", "latency", "min_power"):
            with self.subTest(objective=objective), tempfile.TemporaryDirectory() as a:
                spec = self.spec(objective=objective, minimum_throughput=1)
                self.assertIsNotNone(optimize(spec, Path(a))["score"])
        with tempfile.TemporaryDirectory() as a:
            spec = self.spec(axes=[{"name": "soc_MHz", "step": 5}])
            result = optimize(spec, Path(a))
            self.assertEqual(result["stop_reason"], "no_meaningful_improvement")
        with tempfile.TemporaryDirectory() as a:
            result = optimize(self.spec(minimum_throughput=1000), Path(a))
            self.assertEqual(result["status"], "BLOCKED_BASELINE")

    def test_simulator_faults_restore_or_report_device_generation_lost(self):
        for fault in ("incorrect", "ignore", "thermal", "cooling", "timeout", "disappear", "reset"):
            with self.subTest(fault=fault):
                backend = SyntheticGPU("demo")
                result = backend.transaction({**BASELINE, "core_MHz": 1150}, "compute", 3, fault)
                self.assertEqual(result["status"], "FAIL")
                self.assertEqual(result["restored"], fault not in ("disappear", "reset"))
                if result["restored"]:
                    self.assertEqual(backend.state, BASELINE)
        with tempfile.TemporaryDirectory() as a:
            spec = self.spec(faults={"2": "reset"})
            result = optimize(spec, Path(a))
            self.assertEqual(result["status"], "BLOCKED_UNRESTORED")
            self.assertEqual(len(result["trials"]), 3)
            self.assertEqual(optimize(spec, Path(a)), result)

    def test_tampered_or_other_spec_ledger_is_rejected(self):
        with tempfile.TemporaryDirectory() as a:
            directory = Path(a)
            optimize(self.spec(), directory, max_new=1)
            with self.assertRaisesRegex(ControlError, "does not match"):
                optimize(self.spec(workload="memory"), directory)
            path = directory / OPTIMIZER_STATE
            report = json.loads(path.read_text())
            report["trials"][0]["samples"][0]["throughput"] = 1e6
            path.write_text(json.dumps(report))
            with self.assertRaisesRegex(ControlError, "deterministic replay"):
                optimize(self.spec(), directory)
