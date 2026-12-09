"""Pure archive checks and owned synthetic process supervision; no ROM required."""
import io
from copy import deepcopy
import json
import os
from pathlib import Path
import signal
import shutil
import stat
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import patch
import zipfile

from firmware import rea_env
from rocm.lab import LabError


class IsolatedReaInputs(unittest.TestCase):
    def archive(self, rows):
        stream=io.BytesIO()
        with zipfile.ZipFile(stream,'w') as archive:
            for name,mode,payload in rows:
                info=zipfile.ZipInfo(name);info.external_attr=mode<<16
                archive.writestr(info,payload)
        stream.seek(0)
        return zipfile.ZipFile(stream)

    def test_archive_accepts_only_bounded_regular_release_tree(self):
        root=rea_env.ROOT_MEMBER
        with self.archive([(root+'/',stat.S_IFDIR|0o755,b''),(root+'/support/analyzeHeadless',stat.S_IFREG|0o755,b'script')]) as archive:
            members,total=rea_env.safe_zip_members(archive)
        self.assertEqual(len(members),2);self.assertEqual(total,6)
        with self.archive([(root+'/large',stat.S_IFREG|0o644,b'1234')]) as archive,patch.object(rea_env,'MAX_EXPANDED',3):
            with self.assertRaises(LabError):rea_env.safe_zip_members(archive)

    def test_archive_rejects_paths_links_special_and_duplicate_members(self):
        root=rea_env.ROOT_MEMBER
        for name,mode in [(root+'/../escape',stat.S_IFREG),('/'+root+'/file',stat.S_IFREG),
                          ('other-root/file',stat.S_IFREG),(root+'\\escape',stat.S_IFREG),
                          (root+'/link',stat.S_IFLNK),(root+'/fifo',stat.S_IFIFO)]:
            with self.subTest(name=name,mode=mode),self.archive([(name,mode,b'content')]) as archive:
                with self.assertRaises(LabError):rea_env.safe_zip_members(archive)
        with self.archive([(root+'/file',stat.S_IFREG,b'first')]) as archive:
            info=archive.infolist()[0]
            with patch.object(archive,'infolist',return_value=[info,info]):
                with self.assertRaises(LabError):rea_env.safe_zip_members(archive)
        with self.archive([(root+'/file',stat.S_IFREG,b'first')]) as archive:
            archive.infolist()[0].flag_bits|=1
            with self.assertRaises(LabError):rea_env.safe_zip_members(archive)

    def test_external_paths_and_archive_verification_preserve_inputs(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);original=root/'original.zip';original.write_bytes(b'not the pinned package')
            linked=root/'linked';linked.symlink_to(root,target_is_directory=True)
            with self.assertRaises(LabError):rea_env.external(linked/'output')
            with self.assertRaises(LabError):rea_env.verify_archive(original)
            self.assertEqual(original.read_bytes(),b'not the pinned package')
            self.assertFalse((root/'output').exists())

    def test_launcher_version_requires_exact_release(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);(root/'jdk/bin').mkdir(parents=True)
            (root/'jdk/bin/javac').write_bytes(b'synthetic');(root/'launcher').write_bytes(b'synthetic')
            with patch.object(rea_env,'verify_archive'),patch.object(rea_env.subprocess,'check_output',return_value='16.7.0\n'):
                with self.assertRaises(LabError):rea_env.stage(root/'archive',root/'destination',root/'jdk',root/'launcher')
            self.assertFalse((root/'destination').exists())

    def test_typed_doctor_requires_healthy_exact_supported_provider(self):
        doc={'healthy':True,'scope':{'providers':['ghidra']},'identity':{'cli_package_version':'6.7.0'},
             'providerInspections':[{'id':'ghidra','configured':True,'available':True,'providerVersion':'12.1.4',
                                     'checks':[{'name':'version','ok':True}]}]}
        with tempfile.TemporaryDirectory() as temp:
            evidence=Path(temp)/'evidence.json';evidence.write_text(json.dumps(doc))
            self.assertEqual(rea_env.validate_output(evidence,'doctor')['status'],'PASS')
            for keys,value in [(('healthy',),'true'),(('scope','providers'),['ida']),
                               (('identity','cli_package_version'),'16.7.0'),
                               (('providerInspections',0,'providerVersion'),'12.2'),
                               (('providerInspections',0,'available'),False),
                               (('providerInspections',0,'checks',0,'ok'),False)]:
                changed=deepcopy(doc);parent=changed
                for key in keys[:-1]:parent=parent[key]
                parent[keys[-1]]=value;evidence.write_text(json.dumps(changed))
                with self.subTest(field=keys),self.assertRaises(LabError):rea_env.validate_output(evidence,'doctor')

    def test_typed_decompilation_binds_operation_subject_and_nonempty_pseudocode(self):
        provider={'id':'ghidra','name':'Ghidra','version':'12.1.4'}
        doc={'evidence_id':'synthetic-reference','predicate_type':'rea.analysis','operation':'procedure_pseudo_code',
             'provider':provider,'analysis_profile':{'provider':provider},'subject':{'digest':{'sha256':'a'*64}},
             'parameters':{'procedure':'0x1000'},'raw_result':{'value':'void synthetic(void) {}'},'normalized_result':'void synthetic(void) {}'}
        with tempfile.TemporaryDirectory() as temp:
            evidence=Path(temp)/'evidence.json';evidence.write_text(json.dumps(doc))
            self.assertEqual(rea_env.validate_output(evidence,'decompile',target_sha256='a'*64,procedure='0x1000')['status'],'PASS')
            for keys,value in [(('operation',),'inventory'),(('provider','version'),'12.2'),
                               (('subject','digest','sha256'),'b'*64),(('parameters','procedure'),'0x2000'),
                               (('raw_result','value'),' '),(('normalized_result',),None)]:
                changed=deepcopy(doc);parent=changed
                for key in keys[:-1]:parent=parent[key]
                parent[keys[-1]]=value;evidence.write_text(json.dumps(changed))
                with self.subTest(field=keys),self.assertRaises(LabError):
                    rea_env.validate_output(evidence,'decompile',target_sha256='a'*64,procedure='0x1000')
            evidence.write_bytes(b'{}')
            with patch.object(rea_env,'MAX_EVIDENCE',1),self.assertRaises(LabError):rea_env.validate_output(evidence,'doctor')

    @unittest.skipUnless(os.name=='posix','owned process groups require POSIX')
    def test_zero_exit_invalid_json_result_cannot_report_pass(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);launcher=root/'synthetic-provider'
            launcher.write_text('#!'+sys.executable+'\nprint("{}")\n');launcher.chmod(0o700)
            with patch.object(rea_env,'environment',return_value=({'rea_launcher':str(launcher)},dict(os.environ))):
                with self.assertRaises(LabError):rea_env.run(root/'environment',root/'result','doctor')
            report=json.loads((root/'result/RUN.json').read_text())
            self.assertEqual(report['exit_code'],0);self.assertEqual(report['status'],'FAIL')
            self.assertEqual(report['output_validation']['status'],'FAIL')

    def test_mcp_missing_evidence_and_timeout_keep_failure_journal(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);target=root/'synthetic-input';target.write_bytes(b'not executable firmware')
            for index,behavior in enumerate([2,0,subprocess.TimeoutExpired(['owned-provider'],300)]):
                output=root/str(index)
                mocked={'side_effect':behavior} if isinstance(behavior,Exception) else {'return_value':behavior}
                with patch.object(rea_env,'environment',return_value=({'rea_launcher':'synthetic-provider'},{})),patch.object(rea_env,'execute',**mocked):
                    with self.assertRaises(LabError):rea_env.run(root/'environment',output,'mcp',target,'0x1000')
                report=json.loads((output/'RUN.json').read_text())
                self.assertEqual(report['status'],'FAIL');self.assertIsNone(report['evidence_sha256'])
                self.assertTrue(report['input_unchanged']);self.assertIsNotNone(report['stdout_sha256'])
                if isinstance(behavior,Exception):self.assertEqual(report['execution_error']['kind'],'PROCESS_TIMEOUT')

    @unittest.skipUnless(shutil.which('node'),'synthetic MCP SDK test requires existing Node')
    def test_mcp_failure_closes_owned_target_client_and_transport(self):
        # Resolve a local synthetic SDK through the same createRequire path as
        # the public package. No package install or REA process is involved.
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);package=root/'node_modules/@modelcontextprotocol/client';package.mkdir(parents=True)
            (root/'launcher.cjs').write_text('// synthetic launcher resolution anchor\n')
            (package/'package.json').write_text(json.dumps({'name':'@modelcontextprotocol/client','exports':{'.':'./index.cjs','./stdio':'./stdio.cjs'}}))
            (package/'index.cjs').write_text('''
const fs=require('node:fs');
const trace=x=>fs.appendFileSync(process.env.TRACE_PATH,x+'\\n');
exports.Client=class {
  async connect(){trace('connect');if(process.env.FAIL_AT==='connect')throw Error('synthetic connect failure');}
  getServerVersion(){return {name:'rea',version:'6.7.0'};}
  async listTools(){return {tools:[]};}
  async callTool(req){trace(req.name);return {isError:req.name===process.env.FAIL_AT,structuredContent:{operation:'procedure_pseudo_code'}};}
  async close(){trace('client.close');if(process.env.FAIL_AT==='client.close')throw Error('synthetic close failure');}
};
''')
            (package/'stdio.cjs').write_text('''
const fs=require('node:fs');const {PassThrough}=require('node:stream');
exports.StdioClientTransport=class {
  constructor(){this.stderr=new PassThrough();}
  async close(){fs.appendFileSync(process.env.TRACE_PATH,'transport.close\\n');}
};
''')
            script=Path(rea_env.__file__).with_name('rea_mcp.mjs')
            for failure in ('connect','analyze_function','client.close'):
                output=root/failure;output.mkdir();trace=root/(failure+'.trace')
                result=subprocess.run([shutil.which('node'),str(script),str(root/'launcher.cjs'),'synthetic-input','0x1000',str(output)],
                                      env=dict(os.environ,TRACE_PATH=str(trace),FAIL_AT=failure),capture_output=True,timeout=10)
                self.assertNotEqual(result.returncode,0)
                observed=trace.read_text().splitlines()
                self.assertIn('client.close',observed);self.assertIn('transport.close',observed)
                if failure!='connect':self.assertIn('close_binary',observed)

    @unittest.skipUnless(os.name=='posix','owned process groups require POSIX')
    def test_successful_owned_synthetic_process_returns_exit_code(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp)
            with (root/'out').open('wb') as stdout,(root/'err').open('wb') as stderr:
                code=rea_env.execute([sys.executable,'-c','print("synthetic provider")'],env=dict(os.environ),stdout=stdout,stderr=stderr,timeout=5)
            self.assertEqual(code,0);self.assertEqual((root/'out').read_bytes(),b'synthetic provider\n')

    @unittest.skipUnless(os.name=='posix' and Path('/proc').is_dir(),'Linux synthetic descendant observation')
    def test_timeout_stops_cli_and_sigterm_ignoring_descendant(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);marker=root/'descendant-pid';script=root/'owned.py'
            script.write_text('import os,signal,time\n'
                              'signal.signal(signal.SIGTERM,signal.SIG_IGN)\n'
                              'child=os.fork()\n'
                              'if child==0:\n'
                              '    while True:time.sleep(1)\n'
                              'else:\n'
                              '    open(os.environ["PID_MARKER"],"w").write(str(child))\n'
                              '    while True:time.sleep(1)\n')
            env=dict(os.environ,PID_MARKER=str(marker))
            try:
                with (root/'out').open('wb') as stdout,(root/'err').open('wb') as stderr:
                    with self.assertRaises(subprocess.TimeoutExpired):
                        rea_env.execute([sys.executable,str(script)],env=env,stdout=stdout,stderr=stderr,timeout=0.5)
                self.assertTrue(marker.is_file())
                pid=int(marker.read_text());status=Path('/proc')/str(pid)/'status'

                def stopped():
                    try:
                        return '\nState:\tZ' in status.read_text()
                    except FileNotFoundError:
                        return True

                deadline=time.monotonic()+3
                while not stopped() and time.monotonic()<deadline:
                    time.sleep(0.02)
                self.assertTrue(stopped(),'owned Java-like descendant remained running')
            finally:
                if marker.is_file():
                    try:os.kill(int(marker.read_text()),signal.SIGKILL)
                    except ProcessLookupError:pass


if __name__=='__main__':unittest.main()
