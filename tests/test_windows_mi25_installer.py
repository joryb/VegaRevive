import ctypes
import os
import subprocess
import unittest

from drivers.windows.install import candidate_for, choose_device, verify_catalog


def intake(*revisions):
    devices = []
    for revision in revisions:
        hardware = rf'PCI\VEN_1002&DEV_6860&SUBSYS_0B041002&REV_{revision}'
        devices.append({'instance_id': hardware + r'\CARD', 'revision_id': revision,
                        'hardware_ids': [hardware], 'compatible_ids': [rf'PCI\VEN_1002&DEV_6860&REV_{revision}']})
    return {'devices': devices, 'os_target': {'architecture': 'amd64', 'major': 10, 'minor': 0,
                                              'build': 26100, 'product_type': 1, 'suite_mask': 256}}


class InstallerSelection(unittest.TestCase):
    def test_installer_uses_reviewed_package_for_each_captured_revision(self):
        for revision, package in [('00', 'enterprise-19q1-1'), ('01', 'pro-server-17q4')]:
            device, identity, target = choose_device(intake(revision))
            candidate, matches = candidate_for(identity, target, device['revision_id'])
            self.assertEqual(candidate['id'], package)
            self.assertTrue(all(row['matched_id'].endswith('REV_' + revision) for row in matches))
        device, identity, target = choose_device(intake('06'))
        with self.assertRaisesRegex(ValueError, 'no reviewed original AMD package'):
            candidate_for(identity, target, device['revision_id'])

    def test_one_live_instance_and_corroborating_hardware_revision_required(self):
        both = intake('00', '01')
        with self.assertRaisesRegex(ValueError, 'multiple native MI25'):
            choose_device(both)
        selected = both['devices'][1]['instance_id']
        self.assertEqual(choose_device(both, selected)[0]['revision_id'], '01')
        both['devices'][1]['hardware_ids'][0] = both['devices'][0]['hardware_ids'][0]
        with self.assertRaisesRegex(ValueError, 'corroborated'):
            choose_device(both, selected)

    def test_success_requires_current_matching_inf_catalog_and_valid_chain(self):
        proof = {'scope': 'windows_kernel_policy_catalog_verification', 'inf_sha256': 'a' * 64,
                 'catalog_sha256': 'b' * 64, 'inf_catalog_membership': {'exit_code': 0},
                 'catalog_kernel_policy': {'exit_code': 0}, 'authenticode': {'status': 'Valid'}}
        self.assertTrue(verify_catalog(proof, 'a' * 64, 'b' * 64))
        self.assertFalse(verify_catalog(proof, 'a' * 64, 'c' * 64))
        proof['catalog_kernel_policy']['exit_code'] = 1
        self.assertFalse(verify_catalog(proof, 'a' * 64, 'b' * 64))


@unittest.skipUnless(os.name == 'nt' and ctypes.sizeof(ctypes.c_void_p) == 8, 'requires native Windows SetupAPI')
class WindowsSetupApi(unittest.TestCase):
    def test_open_real_pci_devnode_read_only(self):
        from drivers.windows.pnp import Device, DeviceParameters, Driver, DriverDetail, DriverParameters, Pnp
        self.assertEqual([ctypes.sizeof(t) for t in (Device, DeviceParameters, Driver, DriverDetail, DriverParameters)],
                         [32, 584, 1568, 1584, 32])
        instance = subprocess.check_output(['powershell.exe', '-NoProfile', '-Command',
            '(Get-PnpDevice -PresentOnly | Where-Object InstanceId -like "PCI\\*" | Select-Object -First 1).InstanceId'],
            text=True, timeout=30).strip()
        self.assertTrue(instance.startswith('PCI\\'), 'Windows runner must expose a present PCI device')
        pnp = Pnp()
        status = pnp.status(instance)
        with pnp.device(instance) as (handle, device):
            self.assertEqual(device.devinst, status['devinst'])
            self.assertTrue(handle)
