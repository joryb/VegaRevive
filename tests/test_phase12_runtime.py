"""Real compressed-carrier format and native RCCL dependency selection."""
import ctypes as c
import ctypes.util
from pathlib import Path
import struct
import tempfile
import unittest
from rocm.inventory import linked_library,paired_code_objects
from rocm.community_runtime import included
from rocm.lab import LabError
from test_phase9_linked import bundle,gpu


class ComputeRuntimeSelection(unittest.TestCase):
    def test_compute_keeps_rccl_and_its_smi_dependency_in_the_actual_installed_prefixes(self):
        for name in ('usr/local/lib/librccl.so.1.0.70201','opt/rocm-7.2.1/lib/librocm_smi64.so.1'):
            self.assertTrue(included(name,'compute'));self.assertFalse(included(name,'llama'))
        self.assertFalse(included('usr/local/bin/run-user-script','compute'))
        self.assertFalse(included('opt/rocm-7.2.1/lib/librccl.so.1.0.70201','compute'))
        self.assertTrue(included('opt/rocm-7.2.1/lib/librccl.so.1.0.70201','all'))


@unittest.skipUnless(ctypes.util.find_library('zstd'),'system libzstd not available; no dependency installed automatically')
class LinkedCompressedCodeObjects(unittest.TestCase):
    def compressed(self,raw):
        library=c.CDLL(ctypes.util.find_library('zstd'))
        library.ZSTD_compress.argtypes=(c.c_void_p,c.c_size_t,c.c_void_p,c.c_size_t,c.c_int)
        library.ZSTD_compress.restype=c.c_size_t
        output=c.create_string_buffer(len(raw)+512)
        length=library.ZSTD_compress(output,len(output),raw,len(raw),3)
        self.assertLess(length,len(output))
        return struct.pack('<4sHHQQQ',b'CCOB',3,1,32+length,len(raw),0)+output.raw[:length]

    def elf(self,fat):
        names=b'\0.shstrtab\0.hip_fatbin\0';names_at=64+3*64;fat_at=names_at+len(names)
        raw=bytearray(fat_at+len(fat));raw[:7]=b'\x7fELF\x02\x01\x01'
        struct.pack_into('<Q',raw,40,64);struct.pack_into('<HHH',raw,58,64,3,1)
        struct.pack_into('<IIQQQQIIQQ',raw,128,1,3,0,0,names_at,len(names),0,0,1,0)
        struct.pack_into('<IIQQQQIIQQ',raw,192,11,1,0,0,fat_at,len(fat),0,0,1,0)
        raw[names_at:fat_at]=names;raw[fat_at:]=fat
        return bytes(raw)

    def test_mixed_compressed_and_plain_carriers_cover_every_object(self):
        fat=self.compressed(bundle())+bytes(8)+bundle()
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'library.so';path.write_bytes(self.elf(fat));r=linked_library(path)
            self.assertEqual(r['architectures'],{'gfx900':2});self.assertEqual(r['bundle_count'],2)
            self.assertIsNone(r['code_objects'][0]['section_relative_offset'])
            self.assertEqual(r['gpu_execution'],'NOT_RUN')
            path.write_bytes(self.elf(fat[:20]))
            with self.assertRaises(LabError):linked_library(path)

    def test_wrong_non900_declaration_and_oversized_output_are_not_accepted(self):
        wrong=self.compressed(bundle(gpu(0x12f),b'hip-amdgcn-amd-amdhsa--gfx902'))
        with self.assertRaises(LabError):paired_code_objects(wrong)
        raw=bytearray(self.compressed(bundle()));struct.pack_into('<Q',raw,16,129*1024**2)
        with self.assertRaises(LabError):paired_code_objects(raw,128*1024**2)
