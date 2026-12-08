"""Full-byte and semantic regressions; local ROM observations are offline only."""
from hashlib import sha256
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from control.electrical import EXPERIMENT_WATTS
from firmware.parser import RomError
from firmware.variants import (LABELS,RESEARCH_WATTS,artifact,byte_content,extension,power_profiles,
                               compare_three,write_reports,read_input)
from test_phase3_firmware import synthetic_rom,checksum,PP,TUNE
from rom_fixtures import WX,MI25

ROOT=Path(__file__).resolve().parents[1]
PADDED=Path(os.environ.get('VEGAREVIVE_WX_PADDED_ROM',ROOT.parent/'AMD.WX9100-padded.rom'))


class CompleteByteEvidence(unittest.TestCase):
    def test_single_byte_at_end_cannot_hide_in_claimed_padding(self):
        base=b'input';candidate=base+bytes(786432)
        result=extension(base,candidate)
        self.assertTrue(result['padding_only_equivalence_proven'])
        self.assertEqual(result['candidate_extension']['checked_bytes'],786432)
        self.assertEqual(result['candidate_extension']['histogram'],{'0x00':786432})
        altered=candidate[:-1]+b'\x01'
        result=extension(base,altered)
        self.assertFalse(result['padding_only_equivalence_proven'])
        self.assertEqual(result['classification'],'EXTENDED_NONUNIFORM_CONTENT')
        self.assertEqual(result['candidate_extension']['histogram'],{'0x00':786431,'0x01':1})

    def test_equal_length_zero_suffix_does_not_mask_modified_prefix(self):
        base=b'abc';candidate=b'axc'+bytes(100)
        result=extension(base,candidate)
        self.assertEqual(result['classification'],'MODIFIED_PREFIX_WITH_UNIFORM_TRAILER')
        self.assertFalse(result['entire_base_is_identical_prefix'])
        self.assertFalse(result['padding_only_equivalence_proven'])
        self.assertEqual(result['common_identical_bytes'],2)
        self.assertEqual(result['common_modified_bytes'],1)
        self.assertEqual(sum(r['size'] for r in result['byte_runs']),len(candidate))

    def test_ff_truncation_and_empty_extension_are_distinct(self):
        self.assertTrue(extension(b'abc',b'abc'+b'\xff'*19)['padding_only_equivalence_proven'])
        self.assertEqual(extension(b'abc',b'ab')['classification'],'TRUNCATED_CANDIDATE')
        equal=extension(b'abc',b'abc')
        self.assertEqual(equal['classification'],'IDENTICAL_FILE');self.assertIsNone(equal['candidate_extension'])
        self.assertFalse(equal['padding_only_equivalence_proven'])
        self.assertEqual(byte_content(b'abc',3)['histogram'],{})
        self.assertFalse(byte_content(b'abc',3)['zero_or_ff_uniform'])

    def test_type_and_range_bounds_fail_before_any_analysis(self):
        for raw,offset in [(bytearray(b'x'),0),(b'x',True),(b'x',-1),(b'x',2)]:
            with self.subTest(raw=raw,offset=offset),self.assertRaises(ValueError):byte_content(raw,offset)
        for a,b in [(b'',b'x'),(b'x',bytearray(b'x'))]:
            with self.assertRaises(ValueError):extension(a,b)
        with self.assertRaises(ValueError):compare_three({'wx':b'x'})
        with self.assertRaises(RomError):compare_three(dict.fromkeys(LABELS,b'not a ROM'))


class ActualParserIntegration(unittest.TestCase):
    def synthetic(self):
        base=bytes(synthetic_rom());changed=bytearray(base)
        changed[PP+TUNE+1:PP+TUNE+3]=(170).to_bytes(2,'little')
        checksum(changed)
        return {'wx':base,'wx_padded':bytes(changed)+bytes(4096),'mi25':base}

    def test_field_changes_and_integrity_are_derived_from_actual_synthetic_bytes(self):
        inputs=self.synthetic();reports=compare_three(inputs)
        summary=reports['summary.json']
        self.assertEqual(summary['wx_extension']['classification'],'MODIFIED_PREFIX_WITH_UNIFORM_TRAILER')
        pp=summary['artifacts']['wx_padded']['powerplay']
        self.assertEqual(pp['fields']['power_tune/socket_power_limit']['raw_value'],170)
        changes=reports['wx-vs-wx_padded-semantic.json']['changes']
        changed=next(r for r in changes if r['field']=='power_tune/socket_power_limit')
        self.assertEqual((changed['left']['value'],changed['right']['value']),(110,170))
        self.assertEqual(changed['right']['offset'],PP+TUNE+1)
        self.assertEqual(changed['right']['unit'],'W')
        self.assertEqual(reports['wx_padded-parsed.json']['pci_images'][0]['checksum']['valid'],True)
        self.assertEqual(reports['wx_padded-integrity.json']['signature_verification'],'UNKNOWN')
        self.assertEqual(summary['physical_execution'],'NOT_RUN');self.assertFalse(summary['flashable'])
        self.assertEqual(summary['pairs']['wx-vs-mi25']['byte_counts']['modified'],0)
        self.assertEqual(summary['pairs']['wx-vs-mi25']['semantic_changed_or_one_sided_fields'],0)

    def test_byte_reports_cover_every_offset_and_do_not_copy_raw_firmware_chunks(self):
        inputs=self.synthetic();reports=compare_three(inputs)
        for left,right in (('wx','wx_padded'),('wx','mi25'),('wx_padded','mi25')):
            report=reports[left+'-vs-'+right+'-comparison.json'];runs=report['by_file_offset']
            previous=0
            for row in runs:
                self.assertEqual(row['offset'],previous);previous+=row['size']
            self.assertEqual(previous,max(len(inputs[left]),len(inputs[right])))
            encoded=json.dumps(report)
            self.assertNotIn('left_hex',encoded);self.assertNotIn('right_hex',encoded)

    def test_external_outputs_are_new_and_source_inputs_remain_identical(self):
        inputs=self.synthetic();reports=compare_three(inputs)
        with tempfile.TemporaryDirectory() as temp:
            base=Path(temp);source=base/'input.rom';source.write_bytes(inputs['wx'])
            before=sha256(source.read_bytes()).hexdigest()
            output=base/'reports';hashes=write_reports(output,reports)
            self.assertEqual(hashes['summary.json'],sha256((output/'summary.json').read_bytes()).hexdigest())
            self.assertEqual(sha256(source.read_bytes()).hexdigest(),before)
            self.assertEqual(read_input(source),inputs['wx'])
            with self.assertRaises(FileExistsError):write_reports(output,reports)
            link=base/'linked';link.symlink_to(base,target_is_directory=True)
            with self.assertRaises(ValueError):write_reports(link/'escape',reports)
            source_link=base/'source-link';source_link.symlink_to(source)
            with self.assertRaises((OSError,ValueError)):read_input(source_link)

    def test_offline_input_preserves_binary_newlines_and_rejects_empty_or_special(self):
        with tempfile.TemporaryDirectory() as temp:
            base=Path(temp);source=base/'binary.rom';raw=b'\x55\xaa\r\n\x1a\x00\xff'
            source.write_bytes(raw);self.assertEqual(read_input(source),raw)
            source.write_bytes(b'')
            with self.assertRaises(ValueError):read_input(source)
            with self.assertRaises(ValueError):read_input(base)
            if hasattr(os,'mkfifo'):
                fifo=base/'fifo';os.mkfifo(fifo)
                with self.assertRaises(ValueError):read_input(fifo)

    def test_offline_comparison_import_does_not_require_linux_account_database(self):
        code="""import builtins
original=builtins.__import__
def guarded(name,*args,**kwargs):
    if name in ('pwd','control.admission'):raise ImportError('Linux account/admission module intentionally unavailable')
    return original(name,*args,**kwargs)
builtins.__import__=guarded
from firmware.variants import power_profiles
assert len(power_profiles()['profiles'])==7
"""
        subprocess.run([sys.executable,'-c',code],check=True,capture_output=True,text=True,timeout=15)
        with self.assertRaises(ValueError):write_reports(ROOT/'must-not-be-created',reports)

    def test_compare_cli_uses_all_three_paths_and_never_executes_firmware(self):
        inputs=self.synthetic()
        with tempfile.TemporaryDirectory() as temp:
            base=Path(temp);args=[]
            for name,raw in inputs.items():
                path=base/(name+'.rom');path.write_bytes(raw);args+=['--'+name.replace('_','-'),str(path)]
            done=subprocess.run([sys.executable,'-m','firmware.variants','compare',*args,'--output',str(base/'out')],
                                text=True,capture_output=True,check=True)
            receipt=json.loads(done.stdout)
            self.assertTrue(receipt['inputs_unchanged']);self.assertEqual(receipt['physical_execution'],'NOT_RUN')
            self.assertEqual(len(json.loads((base/'out/inputs.json').read_text())['inputs']),3)


class ResearchProfiles(unittest.TestCase):
    def test_seven_unapproved_profiles_preserve_phase10_contract(self):
        rows=power_profiles()['profiles']
        self.assertEqual(tuple(r['per_card_watts'] for r in rows),(100,150,170,200,230,250,300))
        self.assertEqual(EXPERIMENT_WATTS,(150,175,200,250,300))
        for row in rows:
            self.assertEqual(row['status'],'UNAPPROVED_RESEARCH_TARGET')
            self.assertIsNone(row['monitoring_threshold']);self.assertIsNone(row['applied_power_limit'])
            self.assertEqual(row['safe_operating_envelope'],'UNKNOWN');self.assertFalse(row['runtime_write_authority'])
        preview=power_profiles(250,1000)
        self.assertEqual([r['electrical_preview']['reserved_total_watts'] for r in preview['profiles']],
                         [3*w+250 for w in RESEARCH_WATTS])
        self.assertTrue(all(r['electrical_preview']['status']=='PREVIEW_ONLY' for r in preview['profiles']))
        with self.assertRaises(ValueError):power_profiles(250,None)
        with self.assertRaises(ValueError):power_profiles(True,1000)


@unittest.skipUnless(all(p.is_file() for p in (WX,PADDED,MI25)),'restricted local three-ROM references unavailable')
class SuppliedROMObservations(unittest.TestCase):
    def test_new_rom_is_a_different_revision_and_entire_extended_tail_is_zero(self):
        inputs={name:p.read_bytes() for name,p in zip(LABELS,(WX,PADDED,MI25))}
        before={name:sha256(raw).hexdigest() for name,raw in inputs.items()}
        self.assertEqual(before['wx_padded'],'f349ff60f39c98c62a6f89842bb9ca29231174b1a840f1af16811e89da831779')
        reports=compare_three(inputs);summary=reports['summary.json']
        extension=summary['wx_extension']
        self.assertFalse(extension['padding_only_equivalence_proven'])
        self.assertEqual(extension['common_modified_bytes'],149108)
        self.assertEqual(extension['candidate_extension']['histogram'],{'0x00':786432})
        self.assertEqual(extension['candidate_extension']['sha256'],'599c1bb5ffd4b87229a81958f33f1060821cd01cd7aa7ccafa0d862f4522f3f6')
        self.assertEqual(summary['artifacts']['wx_padded']['identification_strings']['config_filename'],'D0510300.100')
        self.assertEqual(summary['artifacts']['wx_padded']['pci_images'][1]['size'],47104)
        self.assertEqual(summary['artifacts']['wx_padded']['psp_entries'],12)
        self.assertEqual(summary['artifacts']['wx']['psp_entries'],11)
        self.assertEqual(summary['artifacts']['wx_padded']['umc_selector0'][0]['value'],0x13600)
        self.assertEqual(summary['artifacts']['mi25']['umc_selector0'][0]['value'],0x13600)
        self.assertEqual(summary['artifacts']['wx_padded']['umc_selector0'][0]['physical_register_semantics'],'UNKNOWN')
        self.assertIn('earlier WX GOP reference only',summary['artifacts']['wx_padded']['display']['gate_scope'])
        self.assertEqual({name:sha256(raw).hexdigest() for name,raw in inputs.items()},before)

    @unittest.skipUnless(importlib.util.find_spec('uefi_firmware'),'optional existing uefi-firmware decompressor unavailable')
    def test_decompressed_new_gop_is_bound_to_its_own_pe_entry_and_checksum(self):
        _,old=artifact(WX.read_bytes(),decompress_efi=True)
        _,new=artifact(PADDED.read_bytes(),decompress_efi=True)
        self.assertEqual(new['efi'][0]['pe']['sha256'],'c1f6b85c3ff8f6ed79d6d00359bbcd484f2c51220153f8c88160d7cea182d58a')
        self.assertNotEqual(old['efi'][0]['pe']['sha256'],new['efi'][0]['pe']['sha256'])
        self.assertEqual(new['efi'][0]['pe']['entry_rva'],0x14d4)
        self.assertEqual(new['efi'][0]['decompressed_bytes'],77536)
        self.assertEqual(new['efi'][0]['pe']['checksum']['status'],'PASS')
        self.assertEqual(new['efi'][0]['pe']['certificate_trust'],'NOT_VERIFIED')


if __name__=='__main__':unittest.main()
