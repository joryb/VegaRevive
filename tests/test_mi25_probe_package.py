"""Check deployment target selection without creating a physical GPU workload."""
from pathlib import Path
import runpy
import shutil
import subprocess
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]


@unittest.skipUnless(shutil.which('glslc') and shutil.which('c++') and
                     Path('/usr/include/vulkan/vulkan.h').exists(), 'needs Vulkan build tools')
class ProbeTargetTest(unittest.TestCase):
    def test_release_and_apu_filters(self):
        package = runpy.run_path(str(ROOT / 'scripts/package-deployment.py'))
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            apu = directory / 'vulkan-gfx902-smoke'
            apu.mkdir()
            subprocess.run(['c++', '-std=c++17', '-DVEGAREVIVE_GFX902_SMOKE',
                            ROOT / 'kernels/vulkan_probe.cpp', '-o', apu / 'probe', '-lvulkan'],
                           check=True)
            check = '--check-mi25-target'
            self.assertEqual(subprocess.run([apu / 'probe', check]).returncode, 1)
            release = package['build_mi25_probe'](directory)
            subprocess.run([release / 'probe', check], check=True)
            self.assertTrue((release / 'probe.spv').stat().st_size)
