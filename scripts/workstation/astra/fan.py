import os
import signal
import socket
import sys
import time
from pathlib import Path


def duty(t):
    points = [(30, 35), (40, 45), (50, 60), (60, 80), (65, 100)]
    for (a, b), (c, d) in zip(points, points[1:]):
        if t <= c:
            return round(b + (d - b) * max(0, t - a) / (c - a))
    return 100


def minimum():
    try:
        floor = int(Path("/run/vegarevive-astra/floor").read_text())
    except FileNotFoundError:
        return 35
    if not 35 <= floor <= 100:
        raise ValueError("bad fan floor")
    return floor


def hottest():
    values = []
    for slot in ("03", "06"):
        (h,) = Path("/sys/bus/pci/devices/0000:" + slot + ":00.0/hwmon").glob("hwmon*")
        if (h / "name").read_text().strip() != "amdgpu":
            raise ValueError(slot)
        for i, label in enumerate(("edge", "junction", "mem"), 1):
            if (h / f"temp{i}_label").read_text().strip() != label:
                raise ValueError(label)
            v = int((h / f"temp{i}_input").read_text()) / 1000
            if not 0 < v < 150:
                raise ValueError(v)
            values.append(v)
    return max(values)


def controller():
    (h,) = [
        p.parent
        for p in Path("/sys/class/hwmon").glob("hwmon*/name")
        if p.read_text().strip() == "nct6791"
    ]
    if (h / "pwm4_mode").read_text().strip() != "1":
        raise ValueError("Not PWM")
    return h


def main():
    h = controller()
    mode = h / "pwm4_enable"
    pwm = h / "pwm4"
    if sys.argv[1] == "restore":
        if mode.read_text().strip() == "1":
            mode.write_text("5\n")
        return
    if mode.read_text().strip() != "5":
        raise ValueError("Expected BIOS mode 5")
    if sys.argv[1] == "test":
        assert [duty(t) for t in [20, 30, 40, 50, 60, 65, 90]] == [35, 35, 45, 60, 80, 100, 100]
        print(h, hottest(), duty(hottest()))
        return
    assert sys.argv[1] == "run"

    def stop(*args):
        raise SystemExit()

    signal.signal(signal.SIGTERM, stop)
    sock = socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM)
    sock.connect(os.environ["NOTIFY_SOCKET"])
    last = round(int(pwm.read_text()) * 100 / 255)
    old = None
    try:
        mode.write_text("1\n")
        while True:
            try:
                t = hottest()
                rpm = int((h / "fan4_input").read_text())
                if rpm < 1000:
                    raise ValueError("low RPM " + str(rpm))
                target = max(duty(t), minimum())
                speed = max(target, last - 2)
                status = f"peak {t:.1f} C, fan4 {rpm} RPM, {speed}%"
                fault = False
            except (OSError, ValueError) as e:
                speed = 100
                status = "full speed, sensor fault: " + str(e)
                fault = True
            if mode.read_text().strip() != "1":
                raise RuntimeError("PWM control changed")
            # NCT6791 reports manual mode as disabled at 255. Keep PWM control visible.
            value = min(254, round(speed * 255 / 100))
            if int(pwm.read_text()) != value:
                pwm.write_text(str(value) + "\n")
            if fault != old:
                print(status, flush=True)
            old = fault
            last = speed
            sock.send(("WATCHDOG=1\nSTATUS=" + status).encode())
            time.sleep(2)
    finally:
        mode.write_text("5\n")


if __name__ == "__main__":
    main()
