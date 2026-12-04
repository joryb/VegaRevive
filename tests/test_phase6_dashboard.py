"""HTTP controls remain named, authenticated, local and read-only by default."""
from http.client import HTTPConnection
from http.server import ThreadingHTTPServer
from pathlib import Path
import json
import tempfile
import threading
import unittest
from dashboard.__main__ import Handler
from dashboard.compute import History
from control.engine import Queue
from test_phase6_engine import spec


class QueueDashboard(unittest.TestCase):
    def test_cancellation_requires_configured_local_token_and_known_job(self):
        with tempfile.TemporaryDirectory() as root,ThreadingHTTPServer(('127.0.0.1',0),Handler) as server:
            queue=Queue(Path(root)/'queue',simulation=True);queue.submit(spec('known'))
            server.job_queue=queue;server.job_token=b'a'*64
            thread=threading.Thread(target=server.serve_forever);thread.start()
            try:
                base={'Content-Type':'application/json','Origin':f'http://127.0.0.1:{server.server_port}'}
                for extra,body,status in [({}, {'job':'known'},401),
                    ({'Authorization':'Bearer '+('a'*64),'Origin':'http://other.invalid'},{'job':'known'},403),
                    ({'Authorization':'Bearer '+('a'*64)},{'job':'known','command':'arbitrary'},400),
                    ({'Authorization':'Bearer '+('a'*64)},{'job':'unknown'},400),
                    ({'Authorization':'Bearer '+('a'*64)},{'job':'known'},200)]:
                    connection=HTTPConnection('127.0.0.1',server.server_port)
                    connection.request('POST','/api/jobs/cancel',json.dumps(body),{**base,**extra})
                    response=connection.getresponse();self.assertEqual(response.status,status);response.read();connection.close()
                self.assertTrue((queue.directory/'cancel-known').is_file())
                connection=HTTPConnection('127.0.0.1',server.server_port);connection.request('GET','/api/jobs')
                response=connection.getresponse();value=json.loads(response.read())
                self.assertEqual(value['scope'],'synthetic');self.assertEqual(value['physical_web_dispatch'],'DISABLED')
                connection.close()
            finally:server.shutdown();thread.join()

    def test_history_is_bounded_and_default_has_no_measurements(self):
        history=History();self.assertEqual(history.snapshot()['samples'],[])
        for _ in range(605):history.capture({'devices':[]})
        value=history.snapshot();self.assertEqual(len(value['samples']),600)
        self.assertEqual(value['hardware_certification'],'NOT_RUN')
