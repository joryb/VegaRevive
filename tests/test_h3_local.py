import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from inference.h3 import validate, encode, assets
from inference.h3_api import submit, status


class LocalVideo(unittest.TestCase):
    def test_queue(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            job = submit(root, b'{"prompt":"waves"}', validate)
            self.assertEqual(status(root/job)['status'], 'QUEUED')
            for bad in [{'first':'/etc/passwd'}, {'frames':108}, {'last':'a'}, {'backend':'cpu'}]:
                with self.assertRaises(ValueError):
                    submit(root, json.dumps({'prompt':'waves', **bad}), validate)
            for model in ['fl2va','ref2va']:
                self.assertEqual(len(list(assets(model))), 4)

    @unittest.skipUnless(shutil.which('ffmpeg') and shutil.which('ffprobe'), 'FFmpeg required')
    def test_av_integrity(self):
        for video in ['testsrc2=','color=black:']:
            with tempfile.TemporaryDirectory() as tmp:
                d = Path(tmp)
                subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i',video+'size=256x256:rate=24',
                                '-f','lavfi','-i','sine=frequency=500','-t','0.916667',
                                '-c:v','mpeg4','-threads','1','-c:a','pcm_s16le',d/'raw.avi'],check=True)
                j = dict(width=256,height=256,frames=22)
                if video=='testsrc2=':
                    self.assertGreater(encode(d,j)['audio_seconds'],.9)
                else:
                    with self.assertRaises(ValueError):
                        encode(d,j)
