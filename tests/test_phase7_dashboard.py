from http.client import HTTPConnection
from http.server import ThreadingHTTPServer
import json
import threading
import unittest
from unittest.mock import patch
from dashboard.__main__ import Handler

class PlatformAPIs(unittest.TestCase):
    def test_read_only_views_and_authenticated_selection_previews(self):
        with ThreadingHTTPServer(('127.0.0.1',0),Handler) as server:
            server.control_token=b'a'*64
            thread=threading.Thread(target=server.serve_forever);thread.start()
            try:
                for path in ('/api/platform','/api/diagnostics','/api/models'):
                    with patch('dashboard.__main__.platform_overview',return_value={'hardware_controls':'BLOCKED'}):
                        connection=HTTPConnection('127.0.0.1',server.server_port);connection.request('GET',path)
                        response=connection.getresponse();self.assertEqual(response.status,200);response.read();connection.close()
                origin=f'http://127.0.0.1:{server.server_port}'
                cases=[({}, {'allow_cpu':True},401),({'Authorization':'Bearer '+'a'*64,'Origin':'http://evil.invalid'},{},403),
                       ({'Authorization':'Bearer '+'a'*64},{'command':'shell'},400),
                       ({'Authorization':'Bearer '+'a'*64},[],400),
                       ({'Authorization':'Bearer '+'a'*64},{'allow_cpu':True,'runtime':'cpu'},200)]
                for headers,body,status in cases:
                    c=HTTPConnection('127.0.0.1',server.server_port)
                    c.request('POST','/api/runtime/select',json.dumps(body),{'Origin':origin,'Content-Type':'application/json',**headers})
                    response=c.getresponse();data=response.read();self.assertEqual(response.status,status)
                    if status==200:
                        value=json.loads(data);self.assertFalse(value['hardware_write_authority']);self.assertFalse(value['configuration_persisted'])
                    c.close()
            finally:server.shutdown();thread.join()
