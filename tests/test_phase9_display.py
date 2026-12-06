"""Synthetic display-table carriers and optional supplied-ROM regressions."""
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import struct
import unittest
import os
import tempfile
from unittest.mock import patch

from firmware.display_compat import analyze,compare,candidate,object_id
from firmware.parser import RomError
from firmware.parser.rom import Region,common,decode_display,decode_gpio
from firmware.parser.layouts import SOURCES
from firmware.parser.__main__ import read_rom
from rom_fixtures import WX,MI25


def fixture(connector=True,*,ddc_id=0x90,lookup_ddc=0x90,record_kind=1):
    raw=bytearray(b'\xa5'*256);at=32;length=40 if connector else 8
    raw[at:at+8]=struct.pack('<HBBHBB',length,1,4,8 if connector else 0,int(connector),0x55)
    if connector:
        raw[at+8:at+24]=struct.pack('<HHHHHHHBB',0x3113,24,0x2121,0,33,0,8,0,0x6c)
        raw[at+24:at+40]=bytes([record_kind,4,ddc_id,0,2,4,1,0,255,20,6,15,0,0,0,255])
    raw[128:132]=struct.pack('<HBB',20,2,1)
    raw[132:140]=struct.pack('<IBBBB',21927,8,8,lookup_ddc,0x5d)
    raw[140:148]=struct.pack('<IBBBB',21963,0,0,1,0x5d)
    raw=bytes(raw);regions=[]
    for start,size,name,decoder in [(32,length,'displayobjectinfo',decode_display),(128,20,'gpio_pin_lut',decode_gpio)]:
        region=Region(raw,start,size,name,SOURCES['atom']);revision=common(region);decoder(region)
        result=region.result();result['revision']=list(revision);regions.append(result)
    return raw,{'size':len(raw),'sha256':sha256(raw).hexdigest(),'scope':'SYNTHETIC_CARRIER','atom':{'data_tables':regions}}


class DisplayDependencies(unittest.TestCase):
    def test_graph_resolves_ddc_hpd_and_preserves_unknown_physical_mapping(self):
        raw,report=fixture();graph=analyze(report)
        self.assertEqual(graph['status'],'PASS');self.assertEqual(graph['linux_connector_candidate_count'],1)
        self.assertEqual(graph['paths'][0]['mappings']['ddc']['lane_mux'],0)
        self.assertEqual(graph['paths'][0]['mappings']['ddc']['engine_id'],1)
        self.assertTrue(graph['paths'][0]['mappings']['ddc']['hardware_assisted'])
        self.assertEqual(graph['paths'][0]['mappings']['hpd']['lookup_id'],1)
        self.assertEqual(graph['physical_port_mapping'],'UNKNOWN');self.assertEqual(graph['hardware_execution'],'NOT_RUN')
        self.assertFalse(graph['feature_branches']['LINUX_DRM_KMS']['gop_required_by_this_analysis'])
        self.assertEqual(next(e for e in graph['edges'] if e['to']=='dependency:gop')['contexts'],['UEFI_POST'])
        self.assertEqual(object_id(0x3113)['logical_type'],'DISPLAY_PORT')
        for f in graph['decoded_fields']:
            self.assertEqual(f['original_value'],int.from_bytes(raw[f['offset']:f['offset']+f['width']],'little'))
            self.assertEqual(f['confidence'],'SOURCE_SUPPORTED');self.assertTrue(f['consumers']);self.assertTrue(f['sources'])
        identifiers={n['id'] for n in graph['nodes']}
        self.assertTrue(all(e['from'] in identifiers and e['to'] in identifiers for e in graph['edges']))

    def test_gpio_ambiguity_missing_mapping_revisions_and_offsets_rejected(self):
        _,report=fixture(lookup_ddc=0x91);graph=analyze(report)
        self.assertEqual(graph['status'],'FAIL');self.assertIn('missing',graph['issues'][0]['reason'])
        _,report=fixture();report['atom']['data_tables'][0]['revision']=[1,5]
        with self.assertRaises(RomError):analyze(report)
        _,report=fixture();report['atom']['data_tables'][0]['children'][0]['offset']+=1
        with self.assertRaises(RomError):analyze(report)
        _,report=fixture();gpio=report['atom']['data_tables'][1];gpio['children'].append(deepcopy(gpio['children'][0]))
        with self.assertRaises(RomError):analyze(report)

    def test_single_path_payload_roundtrip_does_not_become_a_rom_patch(self):
        raw,base=fixture(False);other,donor=fixture();before=bytes(raw)
        result=candidate(raw,base,other,donor,0,expected_base_sha256=base['sha256'])
        self.assertEqual(result['status'],'BLOCKED');self.assertFalse(result['production_qualified'])
        self.assertEqual(result['image_generation'],'DISABLED');payload=result['table_payload']
        self.assertEqual(payload['bytes'],40);self.assertEqual(payload['round_trip_structure'],'PASS')
        self.assertIsNone(payload['placement_offset']);self.assertFalse(payload['in_place_patch'])
        self.assertTrue(payload['reserved_header_byte_preserved'])
        self.assertEqual(bytes.fromhex(payload['hex'])[23],0x6c)
        self.assertEqual(len(payload['field_transformations']),6)
        for f in payload['field_transformations']:
            self.assertIsNone(f['target_rom_offset']);self.assertEqual(f['proposed_bytes'],bytes.fromhex(payload['hex'])[f['payload_offset']:f['payload_offset']+f['width']].hex())
        self.assertTrue(any('allocation' in b for b in result['blockers']))
        self.assertEqual(raw,before)
        self.assertEqual(bytes.fromhex(result['rollback']['original_table_bytes']),raw[32:40])
        for mapping in result['gpio_dependencies']['gpio_dependencies'].values():self.assertTrue(mapping['identical_declared_assignment'])
        self.assertEqual(json.dumps(result,sort_keys=True),json.dumps(candidate(raw,base,other,donor,0),sort_keys=True))

    def test_mask_only_is_insufficient_and_reverse_values_are_exact(self):
        raw,base=fixture(False);other,donor=fixture();result=candidate(raw,base,other,donor,0,'mask-only')
        self.assertNotIn('table_payload',result)
        self.assertTrue(any('zero Linux connector' in b for b in result['blockers']))
        field=result['proposed_fields'][0];reverse=result['reverse_field']
        self.assertEqual(field['original_bytes'],reverse['proposed_bytes']);self.assertEqual(field['proposed_bytes'],reverse['original_bytes'])
        self.assertEqual(field['original_value'],reverse['proposed_value']);self.assertEqual(field['proposed_value'],reverse['original_value'])

    def test_source_binding_expected_values_unknown_records_and_labels_fail_closed(self):
        raw,base=fixture(False);other,donor=fixture()
        with self.assertRaises(RomError):candidate(raw,base,other,donor,0,expected_base_sha256='0'*64)
        unsupported=deepcopy(base);unsupported.pop('scope')
        with self.assertRaises(RomError):candidate(raw,unsupported,other,donor,0)
        tampered=deepcopy(donor);tampered['atom']['data_tables'][0]['children'][0]['fields']['device_tag']['value']=128
        with self.assertRaises(RomError):candidate(raw,base,other,tampered,0)
        bad,report=fixture(record_kind=99)
        with self.assertRaises(RomError):candidate(raw,base,bad,report,0)
        bad,report=fixture(lookup_ddc=0x91)
        with self.assertRaises(RomError):candidate(raw,base,bad,report,0)
        base['hardware_compatibility']='VERIFIED';donor['physical_port_mapping']='VERIFIED'
        self.assertEqual(candidate(raw,base,other,donor,0)['status'],'BLOCKED')
        for index in (-1,1,True):
            with self.assertRaises(RomError):candidate(raw,base,other,donor,index)


@unittest.skipUnless(WX.is_file() and MI25.is_file(),'local reference ROMs absent; synthetic display tests still run')
class RealDisplayReferences(unittest.TestCase):
    def test_six_connector_paths_and_shared_gpio_declarations(self):
        _,base=read_rom(MI25);_,donor=read_rom(WX);result=compare(base,donor)
        self.assertEqual((result['base']['path_count'],result['base']['linux_connector_candidate_count']),(0,0))
        self.assertEqual((result['donor']['path_count'],result['donor']['linux_connector_candidate_count']),(9,6))
        self.assertTrue(all(p['gpio_dependencies']['ddc']['identical_declared_assignment'] and p['gpio_dependencies']['hpd']['identical_declared_assignment']
                            for p in result['gpio_dependency_comparison']))
        self.assertEqual(result['hardware_compatibility'],'UNKNOWN')
        self.assertEqual(sum(c['byte_identical'] for c in result['command_comparison']),9)
        self.assertEqual(next(c for c in result['command_comparison'] if c['name']=='asic_init')['byte_identical'],False)
        paths=result['donor']['paths'][:6]
        self.assertEqual([p['mappings']['ddc']['lookup_id'] for p in paths],[0x90,0x91,0x94,0x95,0x92,0x93])
        self.assertEqual([p['mappings']['hpd']['lookup_id'] for p in paths],[1,2,5,6,3,4])
    def test_all_six_table_payloads_remain_blocked_and_do_not_mutate_sources(self):
        raw,base=read_rom(MI25);other,donor=read_rom(WX)
        for i in range(6):
            p=candidate(raw,base,other,donor,i);self.assertEqual(p['table_payload']['bytes'],40);self.assertEqual(p['status'],'BLOCKED')
        self.assertEqual(sha256(raw).hexdigest(),base['sha256']);self.assertEqual(sha256(other).hexdigest(),donor['sha256'])


def edid_fixture(extensions=0):
    raw=bytearray(128*(extensions+1));raw[:8]=b'\x00\xff\xff\xff\xff\xff\xff\x00'
    raw[8:10]=((1<<10)|(2<<5)|3).to_bytes(2,'big');raw[10:12]=(1234).to_bytes(2,'little');raw[18:20]=b'\x01\x04';raw[126]=extensions
    for start in range(0,len(raw),128):raw[start+127]=(-sum(raw[start:start+127]))%256
    return bytes(raw)


class EdidValidation(unittest.TestCase):
    def test_base_extensions_checksums_lengths_and_no_hardware_claim(self):
        from validation.display import decode_edid
        for count in (0,1,3):
            result=decode_edid(edid_fixture(count));self.assertEqual(result['status'],'PASS');self.assertEqual(result['manufacturer'],'ABC')
            self.assertEqual(result['blocks'],count+1);self.assertEqual(result['physical_display_output'],'NOT_RUN')
        self.assertEqual(decode_edid(b'')['status'],'UNAVAILABLE')
        for raw in (edid_fixture()[:-1],bytes(128),edid_fixture(1)[:128],edid_fixture()[:-1]+bytes([1])):
            self.assertEqual(decode_edid(raw)['status'],'FAIL')
        with self.assertRaises(ValueError):decode_edid(b'x'*32769)


@unittest.skipUnless(os.name=='posix','Linux DRM sysfs fixtures; Windows uses the native DXGI/display collectors')
class ConnectorInventory(unittest.TestCase):
    def tree(self,root):
        pci=root/'pci';drm=root/'drm';pci.mkdir();drm.mkdir();cards=[]
        for index in (0,3):
            bdf=f'0000:{index+1:02x}:00.0';device=pci/bdf;device.mkdir()
            for key,value in [('vendor','0x1002'),('device','0x6860'),('unique_id',str(index+1)),('revision','0x01')]:
                (device/key).write_text(value)
            card=device/'drm'/f'card{index}';card.mkdir(parents=True);(card/'device').symlink_to(device,target_is_directory=True)
            (drm/card.name).symlink_to(card,target_is_directory=True)
            connector=card/(card.name+'-DP-1');connector.mkdir()
            for key,value in [('connector_id',str(index+1)),('status','connected'),('enabled','enabled'),('dpms','On'),('modes','1920x1080\n')]:
                (connector/key).write_text(value)
            (connector/'edid').write_bytes(edid_fixture());(drm/connector.name).symlink_to(connector,target_is_directory=True)
            cards.append((bdf,card,connector))
        return pci,drm,cards

    def test_per_bdf_noncontiguous_cards_and_no_cross_device_inheritance(self):
        from validation.display import collect
        with tempfile.TemporaryDirectory() as t:
            pci,drm,cards=self.tree(Path(t))
            for bdf,card,connector in cards:
                result=collect(bdf,pci_root=pci,drm_root=drm)
                self.assertEqual(result['status'],'PASS');self.assertEqual(result['drm_card'],card.name)
                self.assertEqual([c['name'] for c in result['connectors']],[connector.name]);self.assertEqual(result['physical_output'],'NOT_RUN')
            (cards[1][2]/'edid').unlink()
            self.assertEqual(collect(cards[1][0],pci_root=pci,drm_root=drm)['status'],'BLOCKED')
            self.assertEqual(collect(cards[0][0],pci_root=pci,drm_root=drm)['status'],'PASS')
    def test_mismatched_card_backpointer_connector_and_symlink_attributes(self):
        from validation.display import collect
        with tempfile.TemporaryDirectory() as t:
            pci,drm,cards=self.tree(Path(t));first,second=cards
            pointer=first[1]/'device';pointer.unlink();pointer.symlink_to(pci/second[0],target_is_directory=True)
            self.assertEqual(collect(first[0],pci_root=pci,drm_root=drm)['status'],'BLOCKED')
            pointer.unlink();pointer.symlink_to(pci/first[0],target_is_directory=True)
            entry=drm/first[2].name;entry.unlink();entry.symlink_to(second[2],target_is_directory=True)
            self.assertEqual(collect(first[0],pci_root=pci,drm_root=drm)['status'],'BLOCKED')
            entry.unlink();entry.symlink_to(first[2],target_is_directory=True)
            attr=first[2]/'edid';attr.unlink();attr.symlink_to(second[2]/'edid')
            result=collect(first[0],pci_root=pci,drm_root=drm);self.assertEqual(result['status'],'BLOCKED');self.assertEqual(result['connectors'][0]['edid']['status'],'UNAVAILABLE')
    def test_device_removal_duplicate_nodes_wrong_vendor_and_empty_inventory(self):
        from validation.display import collect
        with tempfile.TemporaryDirectory() as t:
            pci,drm,cards=self.tree(Path(t));first=cards[0]
            (pci/first[0]/'vendor').write_text('0x10de')
            self.assertEqual(collect(first[0],pci_root=pci,drm_root=drm)['status'],'UNSUPPORTED')
            (pci/first[0]/'vendor').write_text('0x1002')
            extra=pci/first[0]/'drm/card9';extra.mkdir()
            self.assertEqual(collect(first[0],pci_root=pci,drm_root=drm)['status'],'BLOCKED');extra.rmdir()
            (drm/first[2].name).unlink()
            result=collect(first[0],pci_root=pci,drm_root=drm);self.assertEqual(result['status'],'PASS');self.assertEqual(result['display_runtime_status'],'NO_CONNECTORS_EXPOSED')
            self.assertEqual(collect('0000:ff:00.0',pci_root=pci,drm_root=drm)['status'],'BLOCKED')
    def test_duplicate_connector_identity_and_mid_collection_remap_fail_closed(self):
        from validation.display import collect
        import validation.display as display
        with tempfile.TemporaryDirectory() as t:
            pci,drm,cards=self.tree(Path(t));first=cards[0];second=cards[1]
            extra=first[1]/'card0-DP-2';extra.mkdir()
            for name in ('connector_id','status','enabled','dpms','modes','edid'):(extra/name).write_bytes((first[2]/name).read_bytes())
            alias=drm/extra.name;alias.symlink_to(extra,target_is_directory=True)
            self.assertEqual(collect(first[0],pci_root=pci,drm_root=drm)['status'],'BLOCKED')
            alias.unlink()
            original=display.text;swapped=[]
            def race(path,limit=4096):
                value=original(path,limit)
                if path==first[2]/'status' and not swapped:
                    alias=drm/first[2].name;alias.unlink();alias.symlink_to(second[2],target_is_directory=True);swapped.append(True)
                return value
            with patch('validation.display.text',side_effect=race):
                self.assertEqual(collect(first[0],pci_root=pci,drm_root=drm)['status'],'BLOCKED')


if __name__=='__main__':unittest.main()
