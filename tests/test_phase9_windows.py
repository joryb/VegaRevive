"""Generated driver/log fixtures; no installation or hardware evidence."""
from copy import deepcopy
from hashlib import sha256
import unittest
from unittest.mock import patch
from drivers.windows import inf
from drivers.windows.qualification import decoration,selected_sections,rank,known,captured
from drivers.windows.setupapi import parse
from drivers.windows.catalog import detail

TARGET={'architecture':'amd64','major':10,'minor':0,'build':22631,'product_type':1,'suite_mask':256}
ID='PCI\\VEN_1002&DEV_6860&REV_01'
INSTANCE=ID+'\\CARD_A'


def fixture():
    raw=b'''[Version]
DriverVer=10/12/2017,22.19.640.2
CatalogFile=original.cat
[Manufacturer]
AMD=ATI.Mfg,NTamd64.10.0,NTamd64.10.0...14310
[ATI.Mfg.NTamd64.10.0]
Card=Legacy,PCI\\VEN_1002&DEV_6860&REV_01
[ATI.Mfg.NTamd64.10.0...14310]
Card=Modern,PCI\\VEN_1002&DEV_6860&REV_01
'''
    return {'source_sha256':'1'*64,'infs':[{'path':'original.inf','sha256':sha256(raw).hexdigest(),**inf.inspect(raw)}],
            'catalogs':[{'path':'original.cat','sha256':'2'*64}]}


class SetupApiTransactions(unittest.TestCase):
    def test_successful_section_keeps_rejected_alternative_error_and_observed_rank(self):
        raw=f'''>>> [Device Install (Hardware initiated) - {INSTANCE}]
>>> Section start 2026/12/05 12:00:00.001
     dvi: Created Driver Node:
     dvi: HardwareID - {ID}
     dvi: InfName - C:\\Windows\\INF\\oem0.inf
     dvi: Rank - 0x00FF0001
!!!  sig: rejected alternative catalog 0x800b0109
     utl: Driver Node:
     utl: Driver INF - original.inf
     utl: Status - Selected
     utl: Driver Rank - 00FF0000
<<< Section end 2026/12/05 12:00:01.000
<<< [Exit status: SUCCESS]
'''.encode()
        report=parse(raw,instance_id=INSTANCE)
        row=report['transactions'][0]
        self.assertEqual(row['installation_log_status'],'PASS');self.assertEqual(len(row['errors']),1)
        self.assertEqual(row['driver_nodes'][0]['observed_rank'],0x00FF0001)
        self.assertTrue(row['driver_nodes'][1]['selected_in_log'])
        self.assertEqual(row['physical_gpu_execution'],'NOT_RUN');self.assertFalse(report['hardware_write_authority'])
    def test_failure_legacy_and_incomplete_transactions_are_distinct(self):
        for footer,expected in [('<<< [Exit Status(0x00000000)]','PASS'),('<<< [Exit status: FAILURE(0xe0000203)]','FAIL')]:
            raw=f'>>> [Device Install - {INSTANCE}]\n>>> Section start 2026/12/05 12:00:00.000\n<<< [2026/12/05: Section end]\n{footer}\n'.encode()
            self.assertEqual(parse(raw)['transactions'][0]['installation_log_status'],expected)
        truncated=parse(f'>>> [Device Install - {INSTANCE}]\n!!! dvi: failed provisional operation\n'.encode())['transactions'][0]
        self.assertEqual(truncated['installation_log_status'],'NOT_RUN');self.assertFalse(truncated['complete'])
        partial=parse(f'>>> [Device Install - {INSTANCE}]\n>>> [Device Install - {INSTANCE}2]\n'.encode())
        self.assertEqual(len(partial['transactions']),2);self.assertFalse(any(r['complete'] for r in partial['transactions']))
    def test_exact_instance_filter_and_malformed_input(self):
        def section(instance):return f'>>> [Device Install - {instance}]\n>>> Section start 2026/12/05 12:00:00.000\n<<< Section end\n<<< [Exit status: SUCCESS]\n'
        text=(section(INSTANCE)+section(INSTANCE+'2')).encode('utf-16')
        report=parse(text,instance_id=INSTANCE.lower())
        self.assertEqual(report['sections_scanned'],2);self.assertEqual(report['sections_selected'],1)
        self.assertEqual(report['transactions'][0]['instance_id'],INSTANCE)
        missing_start=section(INSTANCE).replace('>>> Section start 2026/12/05 12:00:00.000\n','').encode()
        self.assertEqual(parse(missing_start)['transactions'][0]['installation_log_status'],'NOT_RUN')
        with self.assertRaises(ValueError):parse(b'\x00unsupported')
        with self.assertRaises(ValueError):parse(b'',instance_id='wildcard*')
        with patch('drivers.windows.setupapi.MAX_BYTES',1),self.assertRaises(ValueError):parse(b'xx')


class DriverEligibility(unittest.TestCase):
    def test_catalog_labels_do_not_replace_listed_hardware_ids(self):
        raw=b'''<span id="ScopedViewHandler_version">31.0.21916.2</span>
<span id="ScopedViewHandler_driverModel">Fixture Instinct MI25 label</span>
<div id="driverhwIDs"><div>pci\\ven_1002&amp;dev_15d8&amp;rev_c4</div></div>'''
        report=detail(raw);self.assertFalse(report['native_6860_listed'])
        self.assertEqual(report['listed_hardware_ids'],['PCI\\VEN_1002&DEV_15D8&REV_C4'])
        self.assertEqual(report['catalog_signature_verification'],'NOT_RUN');self.assertIsNone(report['package_sha256'])
        self.assertTrue(detail(raw.replace(b'dev_15d8',b'dev_6860'))['native_6860_listed'])
        with self.assertRaises(ValueError):detail(b'<div id="driverhwIDs">truncated')
        with self.assertRaises(ValueError):detail(raw+raw)
    def test_closest_models_section_supersedes_older_matching_rule(self):
        report=fixture();doc=report['infs'][0]
        selection=selected_sections(doc,TARGET)
        self.assertEqual(selection['selected_sections'],['ati.mfg.ntamd64.10.0...14310'])
        old=deepcopy(TARGET);old['build']=10240
        self.assertEqual(selected_sections(doc,old)['selected_sections'],['ati.mfg.ntamd64.10.0'])
        # A newer applicable Models section may intentionally omit the device.
        doc['models']=[m for m in doc['models'] if m['install_section']=='Legacy']
        result=rank([{'id':'fixture','report':report}],{'hardware_ids':[ID],'compatible_ids':[]},TARGET)
        self.assertEqual(result['candidates'][0]['status'],'NO_RECORDED_MATCH')
    def test_architecture_product_suite_build_and_unknown_precedence(self):
        self.assertEqual(decoration('NTx86.10.0',TARGET)['status'],'INAPPLICABLE')
        self.assertEqual(decoration('NTamd64.10.0.3',TARGET)['status'],'INAPPLICABLE')
        self.assertEqual(decoration('NTamd64.10.0.1.0x80',TARGET)['status'],'INAPPLICABLE')
        self.assertEqual(decoration('NTamd64.10.0...26100',TARGET)['status'],'INAPPLICABLE')
        newer=deepcopy(TARGET);newer.update(major=11,build=1)
        self.assertEqual(decoration('NTamd64.10.0...99999',newer)['status'],'APPLICABLE')
        self.assertEqual(decoration('NTamd64.10.0.xyz',TARGET)['status'],'UNKNOWN')
        doc=fixture()['infs'][0];doc['manufacturers'][0]['decorations']=['NTamd64.10.0','NTamd64.10.0.1']
        self.assertTrue(selected_sections(doc,TARGET)['unresolved'])
    def test_revision_subsystem_and_reported_id_order_are_not_synthesized(self):
        report=fixture()
        actual='PCI\\VEN_1002&DEV_6860&SUBSYS_0C341002&REV_01'
        result=rank([{'id':'fixture','report':report}],{'hardware_ids':[actual,ID],'compatible_ids':[]},TARGET)
        row=result['candidates'][0]['matches'][0]
        self.assertEqual(row['captured_position'],1);self.assertEqual(row['install_section'],'Modern')
        result=rank([{'id':'fixture','report':report}],{'hardware_ids':[actual],'compatible_ids':[]},TARGET)
        self.assertFalse(result['candidates'][0]['matches'])
        result=rank([{'id':'fixture','report':report}],{'hardware_ids':[ID.replace('01','06')],'compatible_ids':[]},TARGET)
        self.assertFalse(result['candidates'][0]['matches'])
        for bad in (ID+'&REV_02','PCI\\VEN_1002&DEV_6860&REV_001'):
            with self.assertRaises(ValueError):rank([],{'hardware_ids':[bad],'compatible_ids':[]},TARGET)
    def test_prior_signature_is_digest_bound_and_never_authorizes_installation(self):
        report=fixture();doc=report['infs'][0]
        evidence={'inf_sha256':doc['sha256'],'catalog_sha256':'2'*64,'os':'SYNTHETIC_WINDOWS',
                  'inf_catalog_membership':{'status':'PASS','exit_code':0},'catalog_kernel_policy':{'status':'PASS','exit_code':0}}
        result=rank([{'id':'fixture','report':report}],{'hardware_ids':[ID],'compatible_ids':[]},TARGET,[evidence])
        self.assertTrue(result['candidates'][0]['prior_signature_bound']);self.assertFalse(result['installation_authority'])
        self.assertEqual(result['physical_gpu_execution'],'NOT_RUN')
        changed=deepcopy(evidence);changed['inf_sha256']='3'*64
        result=rank([{'id':'fixture','report':report}],{'hardware_ids':[ID],'compatible_ids':[]},TARGET,[changed])
        self.assertFalse(result['candidates'][0]['prior_signature_bound'])
    def test_actual_known_candidate_boundary_and_captured_identity(self):
        identity={'hardware_ids':[ID],'compatible_ids':['PCI\\VEN_1002&CC_030000','PCI\\CC_0300','PCI\\VEN_1002']}
        result=known(identity,TARGET)
        matched=[r for r in result['candidates'] if r['matches']]
        self.assertEqual([r['id'] for r in matched],['pro-server-17q4'])
        self.assertTrue(matched[0]['prior_signature_bound'])
        self.assertEqual({r['install_section'] for r in matched[0]['matches']},{'ati2mtag_R7500DS'})
        document={'os_target':TARGET,'devices':[{'instance_id':INSTANCE,**identity}]}
        self.assertEqual(captured(document,INSTANCE.lower()),(identity,TARGET))
        document['devices'].append(deepcopy(document['devices'][0]))
        with self.assertRaises(ValueError):captured(document,INSTANCE)

    def test_original_19q1_native_rev00_is_separate_unverified_candidate(self):
        target=deepcopy(TARGET)
        result=known({'hardware_ids':[ID.replace('REV_01','REV_00')],'compatible_ids':[]},target)
        rows=[r for r in result['candidates'] if r['matches']]
        self.assertEqual([r['id'] for r in rows],['enterprise-19q1-1'])
        self.assertEqual(rows[0]['package_sha256'],'da219f318ef46373abe98adbc0f23b6d76441d51dd62e3d4dc802493f48d6bd9')
        self.assertTrue(rows[0]['prior_signature_bound'])
        self.assertEqual(len(result['additional_signature_evidence']),2)
        for match in rows[0]['matches']:
            self.assertEqual(match['signature']['status'],'PRIOR_OBSERVATION_BOUND')
        selections={(r['inf'].rsplit('/',1)[-1],r['section'],r['install_section']) for r in rows[0]['matches']}
        self.assertEqual(selections,{('C0339267.inf','ati.mfg.ntamd64.10.0.1..14310','ati2mtag_R7500DS'),
                                     ('U0339267.inf','ati.mfg.ntamd64.10.0...16299','ati2mtag_R7500')})
        target['product_type']=3
        server=known({'hardware_ids':[ID.replace('REV_01','REV_00')],'compatible_ids':[]},target)
        found=[m for r in server['candidates'] for m in r['matches']]
        self.assertEqual({r['inf'].rsplit('/',1)[-1] for r in found},{'U0339267.inf'})
        self.assertEqual(rows[0]['driver_initialization'],'NOT_RUN');self.assertFalse(result['installation_authority'])
        modern=next(r for r in result['candidates'] if r['id']=='pro-23q3-1')
        self.assertEqual(modern['matches'],[])
        self.assertEqual(modern['package_sha256'],'66d66234d20a6ac211d2652faa8999a93ad505cf45320818a674b392d493f5bd')


if __name__=='__main__':unittest.main()
