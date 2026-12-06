from copy import deepcopy
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import struct
import subprocess
import tempfile
import unittest
from unittest.mock import patch
from firmware import csource
from firmware.smu_commands import load,decode,generate,bounded_read,download_source
from firmware.smu_tables import decode as table_decode


class CommandInventory(unittest.TestCase):
    def test_all_header_commands_response_codes_and_side_effect_classification(self):
        data=load();self.assertEqual(len(data['commands']),96);self.assertEqual(len(data['feature_bits']),32)
        self.assertEqual(data['versions']['SMU9_DRIVER_IF_VERSION'],14)
        self.assertEqual(next(r['id'] for r in data['commands'] if r['name']=='SetPptLimit'),8)
        for r in data['commands']:
            self.assertEqual(r['semantics']['physical_execution'],'DISABLED')
            self.assertTrue(r['semantics']['mailbox_writes_required'])
            self.assertEqual(r['actual_firmware_support'],'HARDWARE_VALIDATION_REQUIRED')
        self.assertEqual(data['transport']['normal']['parameter_and_readback'],'MP1_C2PMSG_82')
        self.assertIn('return0',data['transport']['host_return_semantics'])
    def test_index_frequency_packed_display_and_rejected_responses_are_separate(self):
        report=decode(0x21,7,0xfd)
        self.assertTrue(report['index_within_abi_capacity']);self.assertEqual(report['firmware_response_status'],'FAIL')
        self.assertFalse(report['physical_execution_allowed']);self.assertEqual(report['hardware_applied_value'],'UNKNOWN')
        self.assertEqual(decode(0x24,4)['status'],'FAIL')
        report=decode(0x4c,(600<<16)|3,1)
        self.assertEqual(report['packed_display_clock'],{'frequency_MHz':600,'selector':3,'selector_name':'PHYCLK'})
        self.assertEqual(decode(0x4c,4)['status'],'FAIL');self.assertEqual(decode(0xe,6)['status'],'FAIL')
        self.assertEqual(decode(0x53)['status'],'UNSUPPORTED');self.assertEqual(decode(1,response=0)['firmware_response_status'],'UNKNOWN')
    def test_wrong_revision_invalid_words_and_untrusted_capability_claims(self):
        for args in ((-1,), (True,), (2**16,), (1,-1), (1,2**32)):
            with self.assertRaises(ValueError):decode(*args)
        with self.assertRaises(ValueError):decode(1,driver_if=15)
        report=decode(4,1<<25,1)
        self.assertEqual(report['selected_features'][0]['name'],'FAN_CONTROL')
        self.assertFalse(report['physical_execution_allowed'])
        self.assertEqual(decode(4,1<<31)['status'],'FAIL')


class SourceLexing(unittest.TestCase):
    def test_transient_origin_throttling_retries_without_redirect_or_digest_bypass(self):
        from urllib.error import HTTPError
        from unittest.mock import MagicMock
        row={'url':'https://raw.githubusercontent.com/locked/file','bytes':3}
        reply=MagicMock();reply.__enter__.return_value=reply;reply.geturl.return_value=row['url'];reply.read.return_value=b'abc'
        throttled=HTTPError(row['url'],429,'throttled',{'Retry-After':'120'},None)
        with patch('urllib.request.urlopen',side_effect=[throttled,reply]) as request,patch('time.sleep') as pause:
            self.assertEqual(download_source(row),b'abc');self.assertEqual(request.call_count,2);pause.assert_called_once_with(10)
        with patch('urllib.request.urlopen',side_effect=[throttled]*3),patch('time.sleep'):
            with self.assertRaises(HTTPError):download_source(row)
        reply.geturl.return_value='https://unrelated.invalid/file'
        with patch('urllib.request.urlopen',return_value=reply):
            with self.assertRaises(ValueError):download_source(row)

    def test_source_and_inventory_inputs_reject_special_files_and_growth(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/'source';p.write_bytes(b'')
            real_fstat=os.fstat;first=True
            def grow(fd):
                nonlocal first
                before=real_fstat(fd)
                if first:
                    first=False;p.write_bytes(b'1234567')
                return before
            with patch('firmware.smu_commands.os.fstat',side_effect=grow):
                with self.assertRaises(ValueError):bounded_read(p,5)
            with self.assertRaises(ValueError):bounded_read(Path(t),1024)
            if hasattr(os,'mkfifo'):
                fifo=Path(t)/'fifo';os.mkfifo(fifo)
                with self.assertRaises(ValueError):load(fifo)
                p.unlink();os.mkfifo(p)
                with self.assertRaises(ValueError):bounded_read(p,1024)
            p.unlink();p.write_text('{}');link=Path(t)/'link'
            try:link.symlink_to(p)
            except OSError:return
            with self.assertRaises(ValueError):load(link)

    def test_comments_strings_nested_calls_and_multiline_arguments(self):
        text='''// smum_send_msg_to_smc(fake, PPSMC_MSG_TestMessage, 0);
static int selected(struct thing *x) {
 const char *s = "{ smum_send_msg_to_smc(nope) }";
 smum_send_msg_to_smc_with_parameter(x, PPSMC_MSG_SetPptLimit,
   choose(1, values[2]), NULL);
 return 0;
}
'''
        functions=csource.functions(text);self.assertEqual([r['name'] for r in functions],['selected'])
        calls=csource.calls(text,r'smum_send_msg_to_smc(?:_with_parameter)?')
        self.assertEqual(len(calls),1);self.assertEqual(calls[0]['arguments'][2],'choose(1, values[2])')
        with self.assertRaises(ValueError):csource.closing('(',0)
    def test_forged_source_manifest_and_revisions_are_rejected(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t);(p/'sources.json').write_text(json.dumps({'commit':'0'*40,'files':[]}))
            with self.assertRaises(ValueError):generate(p)
            (p/'sources.json').write_text(json.dumps({'commit':load()['kernel_commit'],'files':[]}))
            with self.assertRaises(ValueError):generate(p)


class AvfsLayouts(unittest.TestCase):
    def test_exact_revision_sizes_offsets_padding_and_fixed_point(self):
        for name,size,count in [('AvfsTable_t',160,33),('AvfsDebugTable_t',388,120),('AvfsFuseOverride_t',128,26)]:
            raw=bytes(size);report=table_decode(raw,name,provenance='SYNTHETIC_FIXTURE')
            self.assertEqual(len(report['fields']),count)
            self.assertEqual(report['hardware_execution'],'NOT_RUN');self.assertFalse(report['physical_write_authority'])
            self.assertTrue(report['unknown_spans'])
            for bad in (raw[:-1],raw+b'\0'):
                with self.assertRaises(ValueError):table_decode(bad,name)
        raw=bytearray(128);struct.pack_into('<I',raw,76,4000);struct.pack_into('<i',raw,4,-16777216)
        report=table_decode(bytes(raw),'AvfsFuseOverride_t',base_offset=4096)
        fields={r['name']:r for r in report['fields']}
        self.assertEqual(fields['InversionVoltage']['offset'],4096+76)
        self.assertEqual(fields['InversionVoltage']['interpreted_value'],1000)
        self.assertEqual(fields['VFT0_m1']['interpreted_value'],-1)
        self.assertIsNone(fields['VFT0_b']['interpreted_value'])
        with self.assertRaises(ValueError):table_decode(bytes(raw),'AvfsFuseOverride_t',driver_if=15)
    def test_nonfinite_float_bits_remain_exact_and_json_is_finite(self):
        raw=bytearray(160);struct.pack_into('<I',raw,0,0x7fc00001)
        report=table_decode(bytes(raw),'AvfsTable_t')
        self.assertEqual(report['fields'][0]['raw_integer_bits'],0x7fc00001)
        self.assertIsNone(report['fields'][0]['original_value']);json.dumps(report,allow_nan=False)


class ConsumerEvidence(unittest.TestCase):
    def test_preserved_rom_fields_bind_driver_requests_not_electrical_limits(self):
        root=Path(__file__).resolve().parents[1]
        for name,expected in [('mi25',110),('wx9100',170)]:
            report=json.loads((root/f'firmware/analysis/phase9/{name}-consumers.json').read_text())
            fields={r['path']:r for r in report['fields']}
            self.assertEqual(fields['powerplayinfo/power_tune/socket_power_limit']['original_value'],expected)
            self.assertEqual(fields['asic_profiling_info/minvddc']['derived_driver_value']['VID_driver_integer_conversion'],120)
            self.assertEqual(fields['asic_profiling_info/maxvddc']['derived_driver_value']['VID_driver_integer_conversion'],56)
            self.assertTrue(all(f['safe_operating_limit']=='UNKNOWN' and f['hardware_validation_required'] for f in fields.values()))
            self.assertEqual(report['smc_dpm']['consumer_status'],'UNKNOWN')
            self.assertFalse(report['mutation_authority'])
    def test_offsets_match_available_original_bytes(self):
        from tests.rom_fixtures import MI25,WX
        root=Path(__file__).resolve().parents[1]
        available=False
        for name,path in [('mi25',MI25),('wx9100',WX)]:
            if not path.exists():continue
            available=True;raw=path.read_bytes()
            report=json.loads((root/f'firmware/analysis/phase9/{name}-consumers.json').read_text())
            self.assertEqual(sha256(raw).hexdigest(),report['rom_sha256'])
            for field in report['fields']:
                before=raw[field['offset']:field['offset']+field['size']]
                self.assertEqual(before.hex(),field['original_bytes'])
                self.assertEqual(int.from_bytes(before,'little'),field['original_value'])
        if not available:self.skipTest('local ROM inputs excluded from clean clone; source-bound JSON remains available')


if __name__=='__main__':unittest.main()
