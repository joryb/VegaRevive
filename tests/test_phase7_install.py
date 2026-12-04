from copy import deepcopy
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from sdk.manager import Manager,plan

HOST={'system':'Linux','architecture':'x86_64','os_id':'ubuntu','version':'24.04','kernel':'fixture'}

class Installer(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.parent=Path(self.temp.name);self.root=self.parent/'environments'
        self.archive=self.parent/'sdk.tar.gz';self.archive.write_bytes(b'fixture')
        self.patches=[patch('sdk.manager.host',return_value=HOST),patch('sdk.manager.bundle.verify',return_value={'artifacts':[]}),patch('sdk.manager.bundle.stage',side_effect=self.stage)]
        for p in self.patches:p.start()
        self.addCleanup(self.temp.cleanup)
        for p in self.patches:self.addCleanup(p.stop)

    def stage(self,archive,path):
        path.mkdir();(path/'tool.py').write_text('print(1)\n')
        return {'status':'STAGED_EXPERIMENTAL'}

    def test_plan_is_read_only_and_production_is_blocked(self):
        self.assertEqual(plan('cpu',self.root,archive=self.archive)['status'],'BLOCKED')
        self.assertFalse(self.root.exists())
        self.assertEqual(plan('cpu',self.root,archive=self.archive,experimental=True)['status'],'PLANNED')
        self.assertFalse(self.root.exists())

    def test_two_generations_rollback_and_integrity(self):
        m=Manager(self.root,True)
        a=m.install('cpu',archive=self.archive,experimental=True)
        b=m.install('cpu',archive=self.archive,experimental=True)
        self.assertEqual(m.read()['active']['cpu'],b['generation'])
        self.assertEqual(m.rollback('cpu')['active_generation'],a['generation'])
        self.assertEqual(m.verify(a['generation'])['status'],'PASS')
        (Path(a['path'])/'tool.py').write_text('changed')
        with self.assertRaises(ValueError):m.verify(a['generation'])
        result=m.uninstall('cpu')
        self.assertEqual(len(result['preserved_files']),1)
        self.assertTrue((Path(a['path'])/'tool.py').exists())
        self.assertNotIn('cpu',m.read()['active'])

    def test_failed_install_never_replaces_active_and_recovery_retains_partial(self):
        m=Manager(self.root,True);first=m.install('cpu',archive=self.archive,experimental=True)
        with patch('sdk.manager.bundle.stage',side_effect=OSError('fixture interrupted')):
            with self.assertRaises(OSError):m.install('cpu',archive=self.archive,experimental=True)
        state=m.read();self.assertEqual(state['active']['cpu'],first['generation'])
        failed=next(k for k,v in state['generations'].items() if v['status']=='FAILED')
        state['generations'][failed]['status']='PENDING';m.save(state)
        with self.assertRaises(ValueError):m.install('cpu',archive=self.archive,experimental=True)
        self.assertEqual(m.recover()['generations'],[failed])
        self.assertTrue((m.root/'generations'/failed).exists())

    def test_symlink_and_malformed_journal_paths_fail(self):
        target=self.parent/'target';target.mkdir();self.root.symlink_to(target,target_is_directory=True)
        with self.assertRaises(ValueError):Manager(self.root,True)
        self.root.unlink();m=Manager(self.root,True);state=m.read()
        state['generations']['../../escape']={'runtime':'cpu','status':'STAGED_EXPERIMENTAL'};m.save(state)
        with self.assertRaises(ValueError):m.read()

    def test_uninstall_does_not_follow_payload_symlinks(self):
        m=Manager(self.root,True);a=m.install('cpu',archive=self.archive,experimental=True)
        outside=self.parent/'outside';outside.write_text('preserve')
        path=Path(a['path'])/'tool.py';path.unlink();path.symlink_to(outside)
        result=m.uninstall('cpu')
        self.assertTrue(result['preserved_files']);self.assertEqual(outside.read_text(),'preserve')

if __name__=='__main__':unittest.main()

class InstallerLinks(unittest.TestCase):
    def test_internal_library_and_documentation_links_are_hashed_without_following(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t)/'manager';archive=Path(t)/'sdk.tar.gz';archive.write_bytes(b'fixture')
            def stage(a,p):
                p.mkdir();(p/'library').write_bytes(b'library');(p/'alias').symlink_to('library');(p/'optional-doc').symlink_to('missing-doc')
            with patch('sdk.manager.host',return_value=HOST),patch('sdk.manager.bundle.verify',return_value={'artifacts':[]}),patch('sdk.manager.bundle.stage',side_effect=stage):
                m=Manager(root,True);row=m.install('cpu',archive=archive,experimental=True)
                self.assertEqual(m.verify(row['generation'])['status'],'PASS')
                self.assertEqual(m.uninstall('cpu')['removed_files'],3)

class RuntimeGeneratedFiles(unittest.TestCase):
    def test_python_bytecode_is_reported_without_mistaking_it_for_source_corruption(self):
        import contextlib,importlib.util,io
        with tempfile.TemporaryDirectory() as t:
            root=Path(t)/'manager';archive=Path(t)/'sdk.tar.gz';archive.write_bytes(b'fixture')
            def stage(a,p):p.mkdir();(p/'tool.py').write_text('value=42\n')
            with patch('sdk.manager.host',return_value=HOST),patch('sdk.manager.bundle.verify',return_value={'artifacts':[]}),patch('sdk.manager.bundle.stage',side_effect=stage):
                m=Manager(root,True);row=m.install('cpu',archive=archive,experimental=True)
                specification=importlib.util.spec_from_file_location('vr_test_fixture',Path(row['path'])/'tool.py')
                module=importlib.util.module_from_spec(specification);specification.loader.exec_module(module)
                self.assertEqual(module.value,42)
                result=m.verify(row['generation'])
                self.assertEqual(result['status'],'PASS');self.assertTrue(result['untracked_files'])
                self.assertEqual(result['runtime_execution_integrity'],'NOT_VERIFIED')
                removed=m.uninstall('cpu');self.assertTrue(removed['preserved_files'])
