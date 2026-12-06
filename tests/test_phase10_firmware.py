import unittest
from unittest.mock import patch
from pathlib import Path
from firmware.coverage import coverage,integrity,umc_trace,COMMAND12,span
from test_phase3_firmware import synthetic_rom
from rom_fixtures import WX,MI25


class IntegrityIntersections(unittest.TestCase):
    def test_checksum_is_not_authentication_and_uncovered_is_unknown(self):
        result=integrity(bytes(synthetic_rom()),(0x100,2))
        self.assertEqual(result['query']['checksum_intersections'][0]['kind'],'LEGACY_SUM8')
        self.assertEqual(result['query']['cryptographic_coverage'],'UNKNOWN')
        self.assertFalse(result['query']['mutation_authorized'])
        report={'size':512,'pci_images':[],'psp':{'checksum':{'offset':10,'size':10,'valid':True},
            'payloads':[{'index':0,'entry_type':4,'location_status':'bounded_rom_relative_candidate',
                'payload':{'offset':0,'size':512,'fields':{}}}]}}
        # Adjacent ranges do not intersect; aliases still carry unresolved auth.
        query=coverage(report,20,1)
        self.assertEqual(query['checksum_intersections'],[])
        self.assertEqual(query['psp_payload_intersections'][0]['authentication_coverage'],'UNKNOWN')
        self.assertEqual(coverage(report,19,2)['checksum_intersections'][0]['kind'],'PSP_DIRECTORY_FLETCHER32')

    def test_malformed_and_overflowing_queries_fail(self):
        for start,size in [(True,1),(0,True),(-1,1),(0,0),(511,2),(2**100,1),(1,2**100)]:
            with self.subTest(start=start,size=size),self.assertRaises(ValueError):span(start,size,512)
        with self.assertRaises(ValueError):integrity(bytearray(synthetic_rom()))
        with self.assertRaises(ValueError):umc_trace(bytes(synthetic_rom()))

    def test_conditional_symbolic_indirection_preserves_unknown_semantics(self):
        fields=lambda n:{'value':n,'offset':0,'size':4}
        phy={'name':'mc_phyinit','fields':{'umc_register_count':{'value':2}},'children':[
            {'name':'register[0]','fields':{'encoded_register':fields(0x1000000)}},
            {'name':'register[1]','fields':{'encoded_register':fields(0x15c4f)}},
            {'name':'settings_candidate[0]','fields':{'register_value[0]':fields(0x1b600),'register_value[1]':fields(7)}}]}
        report={'sha256':'0'*64,'atom':{'command_tables':[{'index':18,'revision':[1,1],'sha256':COMMAND12,'offset':100,'size':238}],
            'data_tables':[{'name':'vram_info','revision':[2,3],'children':[phy]}]}}
        with patch('firmware.coverage.analyze_rom',return_value=report):
            result=umc_trace(b'fixture')
            indirect=result['rows'][0]
            self.assertEqual(indirect['symbolic_atom_bus_writes'],[{'atom_register':0,'value':0x57220},{'atom_register':1,'value':0},
                {'atom_register':0,'value':0x57224},{'atom_register':1,'value':0x1b600}])
            self.assertEqual(result['rows'][1]['symbolic_mmio_dword_writes'],[{'register_index':0x15c4f,'value':7}])
            self.assertEqual(indirect['physical_register_semantics'],'UNKNOWN')
            self.assertEqual(indirect['symbolic_bus_requires_reg_block'],0)
            self.assertEqual(indirect['actual_caller_reg_block'],'UNKNOWN')
            self.assertTrue(any('nested table calls inherit state' in c for c in result['conditions']))
            self.assertTrue(any('actual caller state is UNKNOWN' in c for c in result['conditions']))
            phy['children'][0]['fields']['encoded_register']['value']=0x2000000
            with self.assertRaises(ValueError):umc_trace(b'fixture')

    @unittest.skipUnless(Path(WX).is_file() and Path(MI25).is_file(),'local restricted ROM references unavailable; clean CI uses synthetic cases')
    def test_real_rom_conditional_paths_and_integrity_alias(self):
        values=[]
        for file in (WX,MI25):
            raw=Path(file).read_bytes();trace=umc_trace(raw);row=next(x for x in trace['rows'] if x['selector']==0)
            values.append(row['value']['value'])
            mapped=integrity(raw,(row['value']['offset'],4))['query']
            self.assertIn(4,[x['entry_type'] for x in mapped['psp_payload_intersections']])
            self.assertEqual(mapped['cryptographic_coverage'],'UNKNOWN')
            self.assertEqual(len(trace['rows']),17)
        self.assertEqual(values,[0x1b600,0x13600])
        self.assertEqual(values[0]^values[1],1<<15)


if __name__=='__main__':unittest.main()
