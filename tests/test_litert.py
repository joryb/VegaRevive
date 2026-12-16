import unittest
from types import SimpleNamespace
from inference.litert import activity,check_request,MODELS


class LiteRT(unittest.TestCase):
    def test_process_attribution(self):
        key=('0000:09:00.0','133','drm-engine-gfx')
        before={key:20}
        self.assertEqual(activity(before,{key:55},key[0]),35)
        for after in ({},before,{key:10},{('0000:08:00.0','133',key[2]):999},
                      {(key[0],'134',key[2]):999}):
            with self.assertRaises(ValueError):
                activity(before,after,key[0])

    def test_text_contract(self):
        a=SimpleNamespace(model='smoke',tokens=16)
        body=dict(model='smoke',messages=[dict(role='user',content='hi')])
        self.assertEqual(check_request(body,a)[1],16)
        for bad in [dict(messages=[]),dict(model='q4'),dict(max_tokens=True),
                    dict(max_tokens=17),dict(tools=[]),dict(stream='true')]:
            with self.assertRaises(ValueError):
                check_request(body|bad,a)

    def test_pins(self):
        for row in MODELS.values():
            self.assertRegex(row['commit'],r'^[a-f0-9]{40}$')
            self.assertRegex(row['files'][0]['sha256'],r'^[a-f0-9]{64}$')
