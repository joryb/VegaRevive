import struct
import tempfile
from pathlib import Path
import unittest
from rocm.inventory import CLANG_BUNDLE,linked_bundle,linked_library
from rocm.lab import LabError


def gpu(flags=0x12c):
    raw=bytearray(64);raw[:9]=b'\x7fELF\x02\x01\x01\x40\x04'
    struct.pack_into('<HH',raw,16,3,224);struct.pack_into('<I',raw,48,flags);return bytes(raw)


def bundle(payload=None,target=b'hip-amdgcn-amd-amdhsa--gfx900'):
    payload=gpu() if payload is None else payload
    offset=len(CLANG_BUNDLE)+8+24+len(target)
    return CLANG_BUNDLE+struct.pack('<Q',1)+struct.pack('<QQQ',offset,len(payload),len(target))+target+payload


class LinkedObjectAudit(unittest.TestCase):
    def test_all_images_are_counted_with_padding_and_mismatches_rejected(self):
        first=bundle();raw=first+b'\0'*32+bundle()
        rows,end=linked_bundle(raw,0);self.assertEqual(len(rows),1);self.assertTrue(rows[0]['native_gfx900_hsa'])
        second,end=linked_bundle(raw,end+32);self.assertEqual(len(second),1);self.assertEqual(end,len(raw))
        for invalid in (bundle(gpu(0x130)),first[:-1],b'CCOB'+bytes(64)):
            with self.assertRaises(LabError):linked_bundle(invalid,0)
        broken=bytearray(first);struct.pack_into('<Q',broken,len(CLANG_BUNDLE)+8,0)
        with self.assertRaises(LabError):linked_bundle(bytes(broken),0)

    def test_linked_elf_all_sections_and_bounded_extents(self):
        names=b'\0.shstrtab\0.hip_fatbin\0';fat=bundle()+b'\0'*8+bundle();shoff=64
        raw=bytearray(64+3*64+len(names)+len(fat));raw[:7]=b'\x7fELF\x02\x01\x01'
        struct.pack_into('<Q',raw,40,shoff);struct.pack_into('<HHH',raw,58,64,3,1)
        names_at=64+3*64;fat_at=names_at+len(names)
        struct.pack_into('<IIQQQQIIQQ',raw,shoff+64,1,3,0,0,names_at,len(names),0,0,1,0)
        struct.pack_into('<IIQQQQIIQQ',raw,shoff+128,11,1,0,0,fat_at,len(fat),0,0,1,0)
        raw[names_at:fat_at]=names;raw[fat_at:]=fat
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/'library';p.write_bytes(raw)
            report=linked_library(p);self.assertEqual(report['bundle_count'],2);self.assertEqual(report['architectures'],{'gfx900':2})
            self.assertEqual(report['gpu_execution'],'NOT_RUN')
            p.write_bytes(raw[:-1])
            with self.assertRaises(LabError):linked_library(p)


if __name__=='__main__':unittest.main()
