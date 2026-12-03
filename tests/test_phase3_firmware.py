"""Phase 3 firmware validation using independent synthetic and optional ROM fixtures."""

import os
import subprocess
import sys
import unittest
from hashlib import sha256
from pathlib import Path
from struct import calcsize, pack_into

from firmware.parser import RomError, analyze_rom
from firmware.powerplay_edit import inspect, plan_edit
from firmware.smu9 import smc_dpm
from rom_fixtures import MI25, WX


MASTER = 0xa0
PP = 0x100
SMC = 0x300
GFX = 0x60
MCLK = 0x7a
FAN = 0xa0
TUNE = 0xc8
UPP_PIN = '3db7f14910211a82f8e2fd2f85cfd9ebbfa7192d'
UPP_CHECKOUT = os.environ.get('VEGAREVIVE_UPP_SOURCE')


def checksum(raw):
    raw[2047] = (-sum(raw[:2047])) % 256
    return raw


def synthetic_rom():
    raw = bytearray(2048)
    raw[:3] = b'\x55\xaa\x04'
    pack_into('<H', raw, 24, 0x20)
    raw[32:40] = b'PCIR\x02\x10\x60\x68'
    pack_into('<H', raw, 42, 24)
    pack_into('<H', raw, 48, 4)
    raw[53] = 0x80
    pack_into('<H', raw, 0x48, 0x60)
    pack_into('<HBB4s', raw, 0x60, 36, 2, 1, b'ATOM')
    pack_into('<H', raw, 0x60 + 32, MASTER)
    pack_into('<HBB', raw, MASTER, 36, 2, 1)
    pack_into('<H', raw, MASTER + 8, SMC)
    pack_into('<H', raw, MASTER + 34, PP)
    pack_into('<HBBBH', raw, PP, 0x110, 8, 1, 0, 86)
    for offset, pointer in [(50, FAN), (56, MCLK), (58, GFX), (62, 0x8a),
                            (64, 0x90), (72, TUNE), (76, 0x94)]:
        pack_into('<H', raw, PP + offset, pointer)
    pack_into('<BBIBHHIBHH', raw, PP + GFX, 0, 2, 80000, 0, 0, 0, 90000, 1, 0, 0)
    pack_into('<BBIBBBIBBB', raw, PP + MCLK, 1, 2, 35000, 0, 0, 0, 50000, 1, 0, 0)
    pack_into('<BBHH', raw, PP + 0x8a, 1, 2, 800, 900)
    pack_into('<BBH', raw, PP + 0x90, 1, 1, 1350)
    pack_into('<BBH', raw, PP + 0x94, 1, 1, 900)
    raw[PP + FAN] = 12
    pack_into('<HH', raw, PP + FAN + 28, 40, 50)
    raw[PP + TUNE] = 7
    pack_into('<H', raw, PP + TUNE + 1, 110)
    pack_into('<HBBHH', raw, SMC, 0x3c0, 3, 1, 0x24, 0x344)
    pack_into('<HHH', raw, SMC + 0x24, 110, 300, 500)
    pack_into('<HH', raw, SMC + 0x24 + 512, 64, 128)
    pack_into('<h', raw, SMC + 0x24 + 576, -7)
    pack_into('<H', raw, SMC + 0x344 + 48 + 12, 500)
    return checksum(raw)


def request(raw, *edits):
    return {'source_sha256': sha256(raw).hexdigest(), 'atom_revision': [8, 1], 'edits': list(edits)}


class TestSyntheticFirmware(unittest.TestCase):
    def test_offline_edit_has_exact_deterministic_reversible_diff(self):
        raw = synthetic_rom()
        before = bytes(raw)
        edit = {'path': 'gfxclk/entry[0]/clock', 'expected_raw': 80000, 'value': '801.02', 'unit': 'MHz'}
        power = {'path': 'power_tune/socket_power_limit', 'expected_raw': 110, 'value': 100, 'unit': 'W'}
        result = plan_edit(raw, request(raw, edit, power))
        self.assertEqual(result, plan_edit(raw, request(raw, power, edit)))
        self.assertEqual(raw, before)
        self.assertFalse(result['flashable'])
        self.assertEqual(result['structural_reparse'], 'PASS')
        self.assertEqual(result['reverse_round_trip'], 'PASS')
        self.assertEqual(result['fields'][0]['proposed_value'], 80102)
        changed = bytearray(before)
        for byte in result['changes']:
            self.assertEqual(changed[byte['offset']], byte['before'])
            changed[byte['offset']] = byte['after']
        recorded = result['integrity']
        self.assertEqual(sum(changed) % 256, recorded['preview_checksum_sum8'])
        self.assertEqual((sum(changed) + recorded['legacy_sum8_compensation']) % 256, 0)
        self.assertFalse(recorded['checksum_compensation_applied'])
        for byte in result['reverse']:
            self.assertEqual(changed[byte['offset']], byte['before'])
            changed[byte['offset']] = byte['after']
        self.assertEqual(before, changed)

    def test_malformed_preview_and_relationships_fail_closed(self):
        raw = synthetic_rom()
        edit = {'path': 'gfxclk/entry[0]/clock', 'expected_raw': 80000, 'value': 80001}
        for changes, message in [((edit, edit), 'duplicate'),
                                 ((dict(edit, expected_raw=9),), 'original value'),
                                 ((dict(edit, value=90001),), 'out of order'),
                                 ((dict(edit, value='800.0100000000000000000000000001', unit='MHz'),),
                                  'exactly representable'),
                                 ((dict(edit, value=2**32),), 'out of range'),
                                 ((dict(edit, value=0),), 'cannot be zero'),
                                 ((dict(edit, path='firmware/thermal_shutdown'),), 'no offline edit policy'),
                                 (({'path': 'mclk/entry[0]/vddci_index', 'expected_raw': 0, 'value': 1},),
                                  'out of range'),
                                 (({'path': 'fan/stop_temperature', 'expected_raw': 40, 'value': 51},),
                                  'exceeds start'),
                                 (({'path': 'fan/minimum_pwm_limit', 'expected_raw': 0, 'value': 101},),
                                  'exceeds 100 percent'),
                                 (({'path': 'vddc/entry[0]/voltage_raw', 'expected_raw': 800, 'value': 0xff01},),
                                  'reserved encodings')]:
            with self.subTest(changes=changes), self.assertRaisesRegex(RomError, message):
                plan_edit(raw, request(raw, *changes))
        with self.assertRaisesRegex(RomError, 'SHA-256 mismatch'):
            plan_edit(raw, dict(request(raw, edit), source_sha256='0' * 64))
        with self.assertRaisesRegex(RomError, 'atom_revision'):
            plan_edit(raw, dict(request(raw, edit), atom_revision=[8, True]))
        raw[0x2ff] ^= 1
        with self.assertRaisesRegex(RomError, 'checksum'):
            plan_edit(raw, request(raw, edit))

    def test_unknown_revisions_and_leakage_encoding_remain_opaque_or_read_only(self):
        raw = synthetic_rom()
        raw[PP + GFX] = 4
        pack_into('<H', raw, PP + 0x8c, 0xff01)
        result = inspect(checksum(raw))
        self.assertTrue(result['subtables']['gfxclk']['opaque'])
        self.assertNotIn('gfxclk/entry[0]/clock', result['fields'])
        leakage = result['fields']['vddc/entry[0]/voltage_raw']
        self.assertEqual(leakage['interpreted_value'], 'virtual leakage voltage ID')
        self.assertFalse(leakage['offline_editable'])

    def test_parser_rejects_aliased_powerplay_subtable_and_legacy_overrun(self):
        raw = synthetic_rom()
        pack_into('<H', raw, PP + 56, GFX)
        with self.assertRaisesRegex(RomError, 'aliased subtable'):
            inspect(raw)
        raw = synthetic_rom() + b'\0' * 512
        pack_into('<H', raw, MASTER + 34, 2044)
        pack_into('<HBB', raw, 2044, 16, 99, 99)
        with self.assertRaisesRegex(RomError, 'exceeds region'):
            inspect(raw)

    def test_table_revisions_select_distinct_field_offsets(self):
        raw = synthetic_rom()
        for revision, stop_offset, multi_gpu in [(10, 30, False), (11, 28, False), (12, 28, True)]:
            with self.subTest(fan_revision=revision):
                raw[PP + FAN] = revision
                fan = inspect(raw)['fields']
                self.assertEqual(fan['fan/stop_temperature']['offset'], PP + FAN + stop_offset)
                self.assertEqual('fan/multi_gpu_throttling_rpm' in fan, multi_gpu)
        for revision, edge_offset, boost in [(5, 39, False), (6, 36, False), (7, 36, True)]:
            with self.subTest(powertune_revision=revision):
                raw[PP + TUNE] = revision
                tune = inspect(raw)['fields']
                self.assertEqual(tune['power_tune/edge_limit']['offset'], PP + TUNE + edge_offset)
                self.assertEqual('power_tune/boost_clock' in tune, boost)

    def test_vram_alias_and_excessive_record_counts_are_bounded(self):
        raw = synthetic_rom()
        pack_into('<H', raw, MASTER, 62)
        pack_into('<H', raw, MASTER + 60, 0x700)
        pack_into('<HBBHH', raw, 0x700, 0x30, 2, 3, 24, 24)
        with self.assertRaisesRegex(RomError, 'aliased VRAM subtable'):
            analyze_rom(raw)
        raw = synthetic_rom()
        for count in (10, 30, 127, 255):
            raw[PP + GFX + 1] = count
            with self.subTest(count=count), self.assertRaisesRegex(RomError, 'exceeds region'):
                inspect(raw)

    def test_editor_rejects_powerplay_overlapping_other_atom_structure(self):
        raw = synthetic_rom()
        pack_into('<HBB', raw, PP + 0x10c, 4, 99, 99)
        pack_into('<H', raw, MASTER + 10, PP + 0x10c)
        checksum(raw)
        edit = {'path': 'gfxclk/entry[0]/clock', 'expected_raw': 80000, 'value': 80001}
        with self.assertRaisesRegex(RomError, 'overlaps another ATOM structure'):
            plan_edit(raw, request(raw, edit))

    def test_smc_abi_layout_and_opaque_bytes(self):
        raw = synthetic_rom()
        result = smc_dpm(raw, analyze_rom(raw))
        self.assertEqual(result['status'], 'ABI_CORRELATED')
        self.assertEqual(result['powerplay']['offset'], SMC + 0x24)
        self.assertEqual(result['powerplay']['length'], 800)
        fields = {field['field']: field for field in result['powerplay']['fields']}
        self.assertEqual((fields['socket_power_limit']['value'], fields['socket_power_limit']['units']), (110, 'W'))
        self.assertEqual(fields['num_memory_channels']['value'], 64)
        self.assertEqual(fields['fuzzy_fan_error_delta']['value'], -7)
        self.assertEqual(fields['fuzzy_fan_error_delta']['legal_encoding_range'], [-32768, 32767])
        self.assertEqual(result['powerplay']['uninterpreted_ranges'][-1]['length'], 12)
        self.assertEqual(result['watermarks']['offset'], SMC + 0x344)
        self.assertEqual(result['watermarks']['length'], 124)
        self.assertEqual(result['watermarks']['fields'][25]['field'], 'dcefclk[1]/min_clock')
        self.assertEqual(result['watermarks']['fields'][25]['value'], 500)
        self.assertFalse(result['editable'])

    def test_smc_hash_revision_and_relative_bounds(self):
        raw = synthetic_rom()
        report = analyze_rom(raw)
        pack_into('<H', raw, SMC + 6, 0x343)
        with self.assertRaisesRegex(RomError, 'digest differs'):
            smc_dpm(raw, report)
        with self.assertRaisesRegex(RomError, 'out of bounds or overlapping'):
            smc_dpm(raw, analyze_rom(raw))
        raw[SMC + 2] = 4
        self.assertEqual(smc_dpm(raw, analyze_rom(raw))['status'], 'UNSUPPORTED_REVISION')


def upp_fields(node, path=()):
    if 'offset' in node:
        if 'Reserved' not in path:
            yield node['offset'], calcsize('<' + node['type']), node['value'], path
        return
    for key, value in node.items():
        if value is not None:
            yield from upp_fields(value, (*path, key))


@unittest.skipUnless(WX.is_file() and MI25.is_file(), 'local WX9100 and MI25 ROM fixtures required')
class TestReferenceFirmware(unittest.TestCase):
    def test_smc_mi25_layout_anchors_and_wx_absence(self):
        wx, mi25 = WX.read_bytes(), MI25.read_bytes()
        result = smc_dpm(mi25, analyze_rom(mi25))
        self.assertEqual(smc_dpm(wx, analyze_rom(wx))['status'], 'ABSENT')
        self.assertEqual(result['table']['offset'], 0x9b74)
        self.assertEqual(result['powerplay']['offset'], 0x9b98)
        self.assertEqual(result['watermarks']['offset'], 0x9eb8)
        self.assertEqual(len(result['powerplay']['fields']), 422)
        self.assertEqual(len(result['watermarks']['fields']), 40)
        fields = {field['field']: field for field in result['powerplay']['fields']}
        for name, number in [('socket_power_limit', 110), ('tdc_limit', 300), ('edc_limit', 0),
                             ('num_memory_channels', 16), ('memory_channel_width', 2048)]:
            with self.subTest(name=name):
                self.assertEqual(fields[name]['value'], number)
        powerplay = inspect(mi25)['fields']
        self.assertEqual([fields[f'acg_frequency[{i}]/value']['value'] * 100 for i in range(8)],
                         [powerplay[f'gfxclk/entry[{i}]/clock']['raw_value'] for i in range(8)])

    def test_phy_difference_matches_indirect_umc_entry(self):
        for source, value, changed_at in [(WX, 0x1b600, 0x9907), (MI25, 0x13600, 0x9777)]:
            with self.subTest(source=source):
                report = analyze_rom(source.read_bytes())
                table = next(row for row in report['atom']['data_tables'] if row['index'] == 28)
                phy = next(row for row in table['children'] if row['name'] == 'mc_phyinit')
                members = {row['name']: row for row in phy['children']}
                descriptor = members['register[9]']['fields']['encoded_register']
                field = members['settings_candidate[0]']['fields']['register_value[9]']
                self.assertEqual(descriptor['value'], 0x01000000)
                self.assertEqual(field['value'], value)
                self.assertEqual(field['offset'] + 1, changed_at)
                self.assertEqual(changed_at - table['offset'], 0x30d)
                self.assertEqual(field['validation_status'], 'UNKNOWN')

    @unittest.skipUnless(UPP_CHECKOUT, 'VEGAREVIVE_UPP_SOURCE must point at pinned UPP source checkout')
    def test_pinned_upp_has_matching_named_field_spans_and_values(self):
        source = Path(UPP_CHECKOUT)
        result = subprocess.run(['git', '-C', str(source), 'rev-parse', 'HEAD'], check=True,
                                capture_output=True, text=True)
        self.assertEqual(result.stdout.strip(), UPP_PIN)
        sys.path.insert(0, str(source / 'src'))
        try:
            from upp.decode import select_pp_struct
        finally:
            sys.path.pop(0)
        for rom, expected in [(WX, 290), (MI25, 282)]:
            with self.subTest(rom=rom):
                raw = rom.read_bytes()
                ours = inspect(raw)
                start = ours['offset']
                decoded = select_pp_struct(bytearray(raw[start:start + ours['length']]))
                upstream = {(offset, width, value): path
                            for offset, width, value, path in upp_fields(decoded)}
                local = {(field['offset'] - start, field['length'], field['raw_value']): key
                         for key, field in ours['fields'].items()}
                self.assertEqual(len(upstream.keys() & local.keys()), expected)
                self.assertFalse(upstream.keys() - local.keys())
                self.assertEqual(len(local.keys() - upstream.keys()), 18)
                self.assertTrue(all(local[key].endswith('_offset') for key in local.keys() - upstream.keys()))
                correspondence = {local[key]: upstream[key] for key in upstream.keys() & local.keys()}
                self.assertEqual(correspondence['gfxclk/entry[7]/clock'], ('GfxclkDependencyTable', 'entries', 7, 'Clk'))
                self.assertEqual(correspondence['power_tune/socket_power_limit'], ('PowerTuneTable', 'SocketPowerLimit'))


if __name__ == '__main__':
    unittest.main()
