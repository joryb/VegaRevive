"""Exercise the installed controller logic against temporary files only."""
import socket
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import control


class WathaiTest(unittest.TestCase):
    def test_curve(self):
        temps = [20, 30, 35, 40, 50, 55, 60, 65, 85]
        self.assertEqual([control.duty(t) for t in temps],
                         [35, 35, 40, 45, 60, 70, 80, 100, 100])

    def test_hot_cool_missing_and_restore(self):
        with tempfile.TemporaryDirectory() as tmp:
            h = Path(tmp)
            for name, value in [('pwm4_enable', 5), ('pwm4', 89), ('fan4_input', 2600)]:
                (h / name).write_text(str(value))
            readings = []
            def tick(seconds):
                self.assertEqual(seconds, 2)
                readings.append(int((h / 'pwm4').read_text()))
                if len(readings) == 4:
                    raise SystemExit
            with socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM) as sock, socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM) as client:
                sock.bind(tmp + '/notify')
                self.enterContext(patch.object(control.socket, 'socket', return_value=client))
                with patch.dict(control.os.environ, NOTIFY_SOCKET=tmp + '/notify'), \
                     patch.object(control.sys, 'argv', ['control.py', 'run']), \
                     patch.object(control, 'controller', return_value=h), \
                     patch.object(control, 'hottest', side_effect=[28, 70, 28, OSError('missing')]), \
                     patch.object(control.signal, 'signal'), \
                     patch.object(control.time, 'sleep', side_effect=tick):
                    with self.assertRaises(SystemExit):
                        control.main()
            self.assertEqual(readings, [89, 255, 250, 255])
            self.assertEqual(int((h / 'pwm4_enable').read_text()), 5)


if __name__ == '__main__':
    unittest.main()
