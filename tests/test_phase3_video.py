"""Check the CPU video fixture and its scalar oracles."""

from importlib import import_module
import hashlib
import json
from pathlib import Path
import unittest


operators = import_module("video-generation.operators")
benchmark = Path(__file__).resolve().parents[1] / "benchmarks/phase3/video-operators-cpu.json"


class VideoOperatorTests(unittest.TestCase):
    def test_uniform_scores_and_causal_attention(self):
        scores = [[[[0], [0]]]]
        samples = [[[[2], [6]]]]
        self.assertEqual(operators.attention_reference(scores, scores, samples, causal=True),
                         [[[[2.0], [4.0]]]])
        self.assertEqual(operators.attention_reference(scores, scores, samples, causal=False),
                         [[[[4.0], [4.0]]]])

    def test_replicates_first_frame_and_respects_temporal_kernel_order(self):
        frames = [[[[[2]], [[5]], [[11]]]]]
        weights = [[[[[1]], [[2]], [[3]]]]]
        result = operators.conv3d_reference(frames, weights, [1])
        self.assertEqual(result, [[[[[13.0]], [[22.0]], [[46.0]]]]])

    def test_checked_in_report_is_bound_to_fixture_and_cpu_only(self):
        report = json.loads(benchmark.read_text())
        self.assertEqual(report["fixture_sha256"], hashlib.sha256(Path(operators.__file__).read_bytes()).hexdigest())
        self.assertEqual(report["scope"], "CPU_OPERATOR_FIXTURE")
        self.assertEqual(report["gpu_execution"], "NOT_RUN")
        self.assertEqual(report["model_execution"], "NOT_RUN")
        self.assertEqual(report["status"], "PASS")
        self.assertEqual(len(report["precisions"]), 2)

    def test_pinned_numpy_backend_and_failure_detection(self):
        try:
            import numpy as np
        except ImportError:
            self.skipTest("optional pinned CPU operator environment is absent")
        if np.__version__ != operators.NUMPY_VERSION:
            self.skipTest("local NumPy differs from the pinned CPU operator environment")
        report = operators.report(np)
        self.assertEqual(report["status"], "PASS")
        for checks in report["precisions"].values():
            self.assertEqual(len(checks), 8)
            self.assertTrue(all(result["status"] == "PASS" for result in checks.values()))
        for bad in (np.array([np.nan], dtype=np.float32), np.array([1], dtype=np.float16),
                    np.array([3], dtype=np.float32), np.ones((1, 1), dtype=np.float32)):
            with self.subTest(bad=bad):
                self.assertEqual(operators.compare(np, bad, [1], "float32")["status"], "FAIL")
