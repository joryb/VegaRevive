from hashlib import sha256
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from hip.collectors import launch

class NestedSupervision(unittest.TestCase):
    def test_nested_collector_keeps_outer_watchdog_process_group(self):
        with tempfile.TemporaryDirectory() as temporary:
            root=Path(temporary);binary=root/'synthetic-collector'
            report={'status':'PASS','devices':[{'hip_index':0,'bdf':'0000:03:00.0'}],'architecture':'gfx900',
                    'scope':'physical_gpu_execution','hardware_certification':'NOT_RUN','measurements':[
                        {'status':'PASS','correctness':'PASS','payload_bytes_per_trial':4096,'seconds':[1,1,1],
                         'median_seconds':1,'payload_GB_per_s':4096/1e9}]}
            binary.write_text('#!/usr/bin/python3\nimport os,json\nr='+repr(report)+'\nr["fixture_process_group"]=os.getpgrp()\nprint(json.dumps(r))\n')
            binary.chmod(0o700);digest=sha256(binary.read_bytes()).hexdigest()
            with patch('hip.collectors.os.access',return_value=True),patch('control.access.inspect_device',return_value={'status':'ACCESSIBLE','kfd':{'status':'PASS'}}):
                for inherit in (False,True):
                    result=launch(binary,digest,[root],[(0,'0000:03:00.0')],4096,3,root/str(inherit),inherit_supervision=inherit)
                    self.assertEqual(result['fixture_process_group']==os.getpgrp(),inherit)
