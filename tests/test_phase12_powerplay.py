from hashlib import sha256
import unittest
from control.powerplay import decode,preview,reverse
from test_phase3_firmware import synthetic_rom,PP

class RamPowerPlay(unittest.TestCase):
    def test_existing_decoder_preserves_unknown_bytes_and_reverses_clock_edit(self):
        raw=bytes(synthetic_rom()[PP:PP+0x110]);fields=decode(raw)
        request={'source_sha256':sha256(raw).hexdigest(),'fingerprint':'a'*64,
                 'edits':[{'path':'gfxclk/entry[0]/clock','expected_raw':80000,'value':80100}]}
        candidate,report=preview(raw,request)
        self.assertEqual(decode(candidate)['gfxclk/entry[0]/clock']['raw_value'],80100)
        self.assertEqual(report['live_upload'],'DISABLED');self.assertFalse(report['flashable'])
        restored=bytearray(candidate)
        for patch in report['reverse']:
            self.assertEqual(restored[patch['offset']],patch['before']);restored[patch['offset']]=patch['after']
        self.assertEqual(bytes(restored),raw)
        self.assertEqual(reverse(candidate, report), raw)
        with self.assertRaises(ValueError):
            reverse(candidate, {**report, 'reverse': report['reverse'] * 2})
        with self.assertRaises(ValueError):
            reverse(candidate, {**report, 'changes': []})
        with self.assertRaises(ValueError):
            reverse(raw, report)
        self.assertGreater(len(fields),100)

    def test_wrong_revision_hash_original_value_and_voltage_change_rejected(self):
        raw=bytes(synthetic_rom()[PP:PP+0x110])
        for corrupt in (raw[:-1],raw[:2]+b'\x09\x01'+raw[4:]):
            with self.assertRaises(ValueError):decode(corrupt)
        base={'source_sha256':sha256(raw).hexdigest(),'fingerprint':'a'*64}
        for edit in [dict(path='gfxclk/entry[0]/clock',expected_raw=1,value=80000),
                     dict(path='vddc/entry[0]/voltage_raw',expected_raw=800,value=850),
                     dict(path='gfxclk/entry[0]/clock',expected_raw=80000,value=95000)]:
            with self.assertRaises(ValueError):preview(raw,{**base,'edits':[edit]})
