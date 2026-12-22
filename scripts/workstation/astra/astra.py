#!/usr/bin/env python3
import math
import os
import subprocess
import sys
import threading
import time
from collections import deque
from pathlib import Path
from statistics import mean

import cairo
import gi

gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
from gi.repository import Gdk, GLib, Gtk  # noqa: E402

import inference  # noqa: E402
import settings as hw  # noqa: E402
from qwen import Monitor, _read, _read_s  # noqa: E402

BG = "0a0e18"
PANEL = "121b2b"
INK = "f1f6ff"
SUB = "aabbd1"
DIM = "8396b2"
COPPER = "ffac67"
MINT = "4de5bb"
IRIS = "b299ff"
BLUE = "67c9ff"
RED = "ff687a"
BORDER = "29374e"
ACCENTS = [COPPER, MINT]
HELPER = "/usr/local/lib/vegarevive-astra/settings.py"


def rgb(col):
    return tuple(bytes.fromhex(col)[i] / 255 for i in range(3))


def col(c, k, a=1):
    c.set_source_rgba(*rgb(k), a)


def text(c, x, y, s, size=13, k=INK, bold=False, align=0, mono=False):
    c.select_font_face("DejaVu Sans Mono" if mono else "Ubuntu Sans", 0, int(bold))
    c.set_font_size(size)
    col(c, k)
    c.move_to(x - c.text_extents(s).x_advance * align, y)
    c.show_text(s)


def rect(c, x, y, w, h, r, k, a=1, edge=None):
    if w <= 0 or h <= 0:
        return
    r = min(r, w / 2, h / 2)
    c.new_sub_path()
    for j, (cx, cy) in enumerate(
        ((x + w - r, y + r), (x + w - r, y + h - r), (x + r, y + h - r), (x + r, y + r))
    ):
        c.arc(cx, cy, r, (j - 1) * math.pi / 2, j * math.pi / 2)
    c.close_path()
    col(c, k, a)
    c.fill_preserve()
    if edge:
        col(c, edge)
        c.set_line_width(1)
        c.stroke()
    else:
        c.new_path()


def line(c, x, y, x2, y2, k=BORDER, a=1, w=1):
    col(c, k, a)
    c.set_line_width(w)
    c.move_to(x, y)
    c.line_to(x2, y2)
    c.stroke()


def disk(c, x, y, r, k, a=1):
    col(c, k, a)
    c.arc(x, y, r, 0, math.tau)
    c.fill()


def fmt(n, unit="", dec=0):
    return "—" if n is None else f"{n:.{dec}f}" + unit


def readfloat(path, factor=1):
    n = _read(path)
    return n * factor if n is not None else None


def mark(c, x, y):
    c.save()
    c.translate(x, y)
    for k, points in [
        (MINT, [(0, 0), (10, 0), (19, 17), (14, 26)]),
        (BLUE, [(17, 9), (22, 0), (32, 0), (22, 18)]),
        (IRIS, [(17, 31), (34, 0), (43, 0), (22, 38)]),
    ]:
        col(c, k)
        c.move_to(*points[0])
        for p in points[1:]:
            c.line_to(*p)
        c.close_path()
        c.fill()
    c.restore()


def chart(c, x, y, w, h, data, colors, limit, grid=True):
    if grid:
        for j in range(5):
            line(c, x, y + h * j / 4, x + w, y + h * j / 4, BORDER, 0.78)
        for j in range(1, 6):
            line(c, x + w * j / 6, y, x + w * j / 6, y + h, BORDER, 0.55)
    for items, k in zip(data, colors):
        pts = []
        for j, v in enumerate(items):
            if v is None:
                pts.append(None)
                continue
            pts.append((x + w * j / max(1, len(items) - 1), y + h * (1 - min(1, max(0, v / limit)))))
        if not pts:
            continue
        group = []
        for p in pts + [None]:
            if p is not None:
                group.append(p)
                continue
            if len(group) > 1:
                c.move_to(*group[0])
                for xy in group[1:]:
                    c.line_to(*xy)
                stroke = c.copy_path()
                c.line_to(group[-1][0], y + h)
                c.line_to(group[0][0], y + h)
                c.close_path()
                grad = cairo.LinearGradient(0, min(z[1] for z in group) - 1, 0, y + h)
                grad.add_color_stop_rgba(0, *rgb(k), 0.24)
                grad.add_color_stop_rgba(1, *rgb(k), 0.01)
                c.set_source(grad)
                c.fill()
                c.append_path(stroke)
                col(c, k)
                c.set_line_width(2)
                c.set_line_join(1)
                c.stroke()
            group = []
        if pts[-1]:
            disk(c, *pts[-1], 6, k, 0.17)
            disk(c, *pts[-1], 3, k)


def gauge(c, x, y, n, k):
    a = math.radians(138)
    span = math.radians(264)
    for j in range(61):
        b = a + span * j / 60
        t = 1 if j % 5 else 5

        def pt(r):
            return (x + math.cos(b) * r, y + math.sin(b) * r)

        line(c, *pt(73), *pt(76 + t), k, 0.4 if j % 5 else 0.9, 1.2)
    for f, color in [(1, "2b384b"), (min(1, max(0, (n or 0) / 100)), k)]:
        c.arc(x, y, 62, a, a + span * f)
        col(c, color)
        c.set_line_width(9)
        c.set_line_cap(1)
        c.stroke()
        c.set_line_cap(0)
    text(c, x, y + 6, fmt(n, "%"), 31, INK, True, 0.5)
    text(c, x, y + 27, "GPU LOAD", 11, SUB, True, 0.5)
    text(c, x - 38, y + 55, "0", 10, DIM, False, 0.5, True)
    text(c, x + 38, y + 55, "100", 10, DIM, False, 0.5, True)


def statusdot(c, x, y, k):
    disk(c, x, y, 8, k, 0.12)
    disk(c, x, y, 4, k)


class Cpu:
    def __init__(self):
        info = dict(
            line.split(":", 1)
            for line in Path("/proc/cpuinfo").read_text().split("\n\n")[0].splitlines()
            if ":" in line
        )
        info = {k.strip(): v.strip() for k, v in info.items()}
        self.name = info["model name"].split(" @")[0].replace("(R)", "").replace(" CPU", "")
        self.cores = info["cpu cores"]
        self.threads = os.cpu_count()
        fam, model, step = [int(info[t]) for t in ("cpu family", "model", "stepping")]
        self.id = f"{((model >> 4) << 16) | (fam << 8) | ((model & 15) << 4) | step:08X}"
        self.sensor = next(
            (
                f.parent
                for f in Path("/sys/class/hwmon").glob("*/temp*_label")
                if _read_s(f) == "Package id 0" and _read_s(f.parent / "name") == "coretemp"
            ),
            None,
        )
        self.prev = None
        self.hist = deque(maxlen=120)
        self.freqs = list(Path("/sys/devices/system/cpu/cpufreq").glob("policy*/scaling_cur_freq"))

    def poll(self):
        with open("/proc/stat") as f:
            v = list(map(int, f.readline().split()[1:9]))
        now = (sum(v), v[3] + v[4])
        self.use = None
        if self.prev and now[0] > self.prev[0]:
            self.use = max(0, min(100, 100 * (1 - (now[1] - self.prev[1]) / (now[0] - self.prev[0]))))
        self.prev = now
        self.hist.append(self.use)
        self.temp, self.crit = [
            readfloat(self.sensor / n, 0.001) if self.sensor else None
            for n in ("temp1_input", "temp1_crit")
        ]
        freqs = [v for p in self.freqs if (v := _read(p))]
        self.freq = mean(freqs) / 1e6 if freqs else None
        self.turbo = _read(hw.CPU / "no_turbo")


class Telemetry:
    def __init__(self):
        self.mon = Monitor()
        self.cpu = Cpu()
        self.power = [deque(maxlen=120), deque(maxlen=120)]
        self.freq = [[], []]
        self.start = time.monotonic()

    def poll(self):
        self.cpu.poll()
        self.mon.poll()
        for i, card in enumerate(self.mon.cards):
            self.power[i].append(card.watts)
            h = self.mon._hwmon[i]
            self.freq[i] = [readfloat(Path(h) / f"freq{j}_input", 1e-6) if h else None for j in (1, 2)]
        self.pwm = readfloat(Path(self.mon._fan_dir) / "pwm4", 100 / 255) if self.mon._fan_dir else None

    def panel(self, c, x, i):
        y = 14
        w = 584
        h = 258
        k = ACCENTS[i]
        m = self.mon
        d = m.cards[i]
        rect(c, x, y, w, h, 17, PANEL, edge=BORDER)
        c.save()
        c.rectangle(x + 1, y + 1, w - 2, h - 2)
        c.clip()
        for j in range(9):
            xx = x + w - 126 + j * 13
            line(c, xx, y + 1, xx - 25, y + 42, k, 0.12, 1)
        c.restore()
        rect(c, x + 18, y + 16, 34, 28, 7, k, 0.14)
        text(c, x + 35, y + 35, "0" + str(i + 1), 13, k, True, 0.5, True)
        text(c, x + 63, y + 36, ("Brown MI25", "Green MI25")[i], 20, INK, True)
        cu = m.cu_counts.get([768, 1536][i])
        flag = m.driver_brown if not i else m.driver_green
        badge = ("CU UNLOCK" if flag == "Y" and cu == 64 else "CHECK CU") if not i else "STOCK CU"
        text(c, x + 218, y + 34, fmt(cu, " CU") + "   /   " + badge, 11, k, True)
        text(c, x + w - 20, y + 34, hw.SLOTS[i] + ":00.0", 12, SUB, False, 1, True)
        line(c, x + 17, y + 57, x + w - 17, y + 57)
        gauge(c, x + 105, y + 150, d.util, k)
        for j, (lbl, n, u) in enumerate(
            [("GPU", d.gpu_c, "°C"), ("HOTSPOT", d.hot_c, "°C"), ("HBM2", d.hbm_c, "°C")]
        ):
            xx = x + 212 + 123 * j
            text(c, xx, y + 83, lbl, 11, SUB, True)
            text(c, xx, y + 109, fmt(n, u), 22, RED if n is not None and n >= 70 else INK, True)
        for j, (lbl, n, lim, u, dec) in enumerate(
            [("Power", d.watts, d.cap_w, " W", 0), ("VRAM", d.vram_used, d.vram_total, " GiB", 1)]
        ):
            yy = y + 136 + j * 39
            text(c, x + 212, yy, lbl, 13, SUB, True)
            warn = not j and n is not None and n >= [109, 250][i]
            text(
                c,
                x + 562,
                yy,
                fmt(n, "", dec) + " / " + fmt(lim, u),
                13,
                RED if warn else INK,
                True,
                1,
                True,
            )
            rect(c, x + 212, yy + 9, 350, 5, 3, "304059")
            if lim and n:
                rect(c, x + 212, yy + 9, 350 * min(1, n / lim), 5, 3, k)
        line(c, x + 17, y + 213, x + w - 17, y + 213)
        for j, (name, value) in enumerate(
            [
                ("Core", fmt(self.freq[i][0], " MHz")),
                ("HBM2", fmt(self.freq[i][1], " MHz")),
                ("Voltage", fmt(d.mv, " mV")),
            ]
        ):
            xx = x + 22 + j * 186
            text(c, xx, y + 240, name, 13, SUB)
            text(c, xx + 154, y + 240, value, 13, INK, True, 1, True)

    def draw(self, widget, c):
        w = widget.get_allocated_width()
        h = widget.get_allocated_height()
        c.scale(w / 1232, h / 688)
        col(c, BG)
        c.paint()
        self.panel(c, 24, 0)
        self.panel(c, 624, 1)
        m = self.mon
        cpu = self.cpu
        rpm = m.fan_rpm
        for j, (title, data, unit, limit) in enumerate(
            [
                ("Temperature", m.hist["temp"], "°C", 100),
                (
                    "Board power",
                    self.power,
                    " W",
                    max(
                        50,
                        10
                        * math.ceil(
                            max([v for series in self.power for v in series if v is not None] + [0])
                            / 10
                        ),
                    ),
                ),
                ("Utilization", m.hist["util"], "%", 100),
            ]
        ):
            x = 24 + j * 400
            y = 288
            rect(c, x, y, 384, 173, 15, PANEL, edge=BORDER)
            text(c, x + 17, y + 27, title, 15, INK, True)
            for n, series in enumerate(data):
                xx = x + 229 + 80 * n
                disk(c, xx, y + 22, 3, ACCENTS[n])
                text(c, xx + 9, y + 27, fmt(series[-1], unit), 12, ACCENTS[n], True, 0, True)
            text(c, x + 16, y + 56, str(limit), 10, DIM, False, 0, True)
            text(c, x + 16, y + 137, "0", 10, DIM, False, 0, True)
            chart(c, x + 44, y + 52, 319, 82, data, ACCENTS, limit)
            text(c, x + 44, y + 156, fmt(min(119, len(data[0]) - 1), " s ago"), 11, DIM)
            text(c, x + 363, y + 156, "Now", 11, SUB, False, 1)
        y = 477
        rect(c, 24, y, 1184, 132, 15, PANEL, edge=BORDER)
        # Processor glyph
        rect(c, 45, y + 24, 34, 34, 6, IRIS, 0.14, IRIS)
        rect(c, 53, y + 32, 18, 18, 3, IRIS, 0.65)
        for j in (0, 1, 2, 3):
            for dy in (-1, 1):
                line(c, 50 + j * 8, y + 41 + dy * 17, 50 + j * 8, y + 41 + dy * 21, IRIS)
                line(c, 62 + dy * 17, y + 29 + j * 8, 62 + dy * 21, y + 29 + j * 8, IRIS)
        text(c, 98, y + 36, cpu.name, 19, INK, True)
        text(
            c,
            98,
            y + 59,
            f"{cpu.cores} cores   /   {cpu.threads} threads    •    CPUID {cpu.id}",
            12,
            SUB,
        )
        text(c, 45, y + 92, "PACKAGE  /  CRITICAL", 10, SUB, True)
        hot = cpu.temp and cpu.crit and cpu.temp >= cpu.crit - 10
        text(
            c,
            45,
            y + 114,
            fmt(cpu.temp, "°C") + " / " + fmt(cpu.crit, "°C"),
            16,
            RED if hot else INK,
            True,
        )
        text(c, 231, y + 92, "MEAN CLOCK", 10, SUB, True)
        text(c, 231, y + 114, fmt(cpu.freq, " GHz", 2), 16, INK, True)
        line(c, 398, y + 17, 398, y + 115)
        text(c, 423, y + 34, "CPU utilization", 15, INK, True)
        text(c, 1178, y + 35, fmt(cpu.use, "%", 1), 22, IRIS, True, 1)
        chart(c, 424, y + 49, 754, 62, [cpu.hist], [IRIS], 100)
        rect(c, 24, 624, 1184, 51, 12, "101827", edge=BORDER)
        total = sum(d.watts for d in m.cards) if all(d.watts is not None for d in m.cards) else None
        for xx, lbl, val, k in [
            (44, "GPU total", fmt(total, " W"), INK),
            (
                240,
                "Wathai",
                fmt(rpm, " RPM") + "  ·  " + fmt(self.pwm, "%"),
                RED if not rpm or rpm < 2000 else MINT,
            ),
            (
                553,
                "Compute",
                fmt(
                    sum(m.cu_counts[b] for b in (768, 1536))
                    if all(b in m.cu_counts for b in (768, 1536))
                    else None,
                    " CU",
                ),
                INK,
            ),
            (766, "RAM", fmt(m.sys_ram_gb, " GiB", 1), INK),
            (970, "Turbo", {0: "Enabled", 1: "Disabled"}.get(cpu.turbo, "—"), IRIS),
        ]:
            text(c, xx, 655, lbl, 13, SUB)
            text(c, xx + 86, 655, val, 13, k, True)


STYLE = """
window,dialog, .background {background:#0a0e18;color:#f1f6ff;font-family:"Ubuntu Sans",sans-serif;font-size:14px;}
headerbar {background:#101725;color:#f1f6ff;border-bottom:1px solid #27344a;box-shadow:none;padding:6px 12px;}
headerbar button.titlebutton {background:transparent; border:0;padding:4px;}
button,combobox button,entry,spinbutton {background:#1d2a40;color:#edf5ff;border:1px solid #33455f;box-shadow:none;text-shadow:none;border-radius:8px;padding:6px 13px;font-weight:bold;}
button:hover,combobox button:hover {background:#2b3d56;}
button:checked,button.apply {color:#081c20;background:#60e5c5;border-color:#60e5c5;}
button:disabled {color:#63778b;background:#182236;border-color:#223147;}
button:checked label,button.apply label {color:#081c20;}
button.apply:disabled label {color:#8396b2;}
label {color:#edf5ff;}
label.sub {color:#a6b7ce;font-size:13px;}
label.note {color:#afc0dd;font-size:14px;}
label.error {color:#ff7388;}
label.heading {font-size:19px;font-weight:bold;}
label.warm {color:#ffac67;}
label.cool {color:#4de5bb;}
label.lilac {color:#b299ff;}
label.small {font-weight:bold;font-size:12px;}
box.card {background:#121b2b;border:1px solid #29374e;border-radius:15px;padding:18px;}
scale trough {background:#2d3c54;min-height:6px;}
scale highlight {background:#63e0c6;}
scale slider {background:#eaf4ff;min-height:16px;min-width:16px;}
scale.warm highlight {background:#ffac67;}
scale.lilac highlight {background:#b299ff;}
switch {background:#384863;}
switch:checked {background:#58d3b9;}
switch slider {background:#f1f6ff;}
menu,menuitem,popover {background:#182236;color:#eaf4ff;}
menuitem:hover {background:#364963;}
"""


def styled(widget, *classes):
    for name in classes:
        widget.get_style_context().add_class(name)
    return widget


def label(s, *classes):
    return styled(Gtk.Label(label=s, xalign=0), *classes)


def box(vertical=False, space=10):
    return Gtk.Box(
        orientation=Gtk.Orientation.VERTICAL if vertical else Gtk.Orientation.HORIZONTAL, spacing=space
    )


def add(b, w, expand=False):
    b.pack_start(w, expand, True, 0)
    return w


def button(title, fn):
    b = Gtk.Button(label=title)
    b.connect("clicked", fn)
    return b


def slider(low, high, unit, style):
    row = box()
    s = styled(Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, low, high, 1), style)
    s.set_draw_value(False)
    s.set_round_digits(0)
    s.set_digits(0)
    add(row, s, True)
    value = add(row, label("", style))
    value.set_width_chars(7)
    s.connect("value-changed", lambda w: value.set_text(fmt(w.get_value(), unit)))
    value.set_text(fmt(s.get_value(), unit))
    return row, s


class Inference:
    def __init__(self, win):
        self.win = win
        self.reader = inference.Reader()
        self.pending = False
        self.data = {"phase": "Connecting"}
        self.history = deque(maxlen=60)
        page = box(True, 12)
        page.set_border_width(20)
        win.stack.add_named(page, "inference")
        header = add(page, styled(box(False, 16), "card"))
        title = add(header, box(True, 5), True)
        self.phase = add(title, label("LOCAL INFERENCE", "cool", "small"))
        self.model = add(title, label("Checking service…", "heading"))
        self.model.set_ellipsize(3)
        self.start = add(header, styled(button("Start server", self.action), "apply"))
        self.stop = add(header, button("Stop server", self.action))
        for b in (self.start, self.stop):
            b.set_sensitive(False)
            b.set_valign(Gtk.Align.CENTER)
        self.canvas = add(page, Gtk.DrawingArea(), True)
        self.canvas.connect("draw", self.draw)
        self.note = add(
            page,
            label(
                "Local only   /   127.0.0.1:8080     •     qwen3268     •     Rates are estimated from one-second samples.",
                "sub",
            ),
        )
        GLib.timeout_add(1000, self.poll)

    def poll(self):
        if not self.pending and not self.win.busy:
            self.request()
        return True

    def request(self, action=None):
        self.pending = True

        def work():
            error = False
            try:
                if action:
                    inference.control(action)
            except Exception:
                error = True
            try:
                result = self.reader.read()
            except Exception:
                result = dict(phase="Service unavailable")
            GLib.idle_add(self.update, result, action, error)

        threading.Thread(target=work, daemon=True).start()

    def update(self, d, action, error):
        if action:
            self.win.busy = False
            self.win.stack.set_sensitive(True)
            self.note.set_text(
                (
                    "Command failed. Check the qwen3268 user service."
                    if error
                    else "Command sent. Check the service status above."
                )
                + "     •     Rates are estimated from one-second samples."
            )
        self.pending = False
        if d.get("session") != self.data.get("session"):
            self.history.clear()
        self.data = d
        self.history.append((time.monotonic(), d.get("live", [None, None])))
        self.phase.set_text(
            "LOCAL INFERENCE     /     "
            + d["phase"].upper()
            + ("     •     VISION" if d.get("vision") else "")
        )
        self.model.set_text(
            d.get(
                "name",
                "Qwen local   ·   Model unconfirmed"
                if d.get("stop")
                else "Qwen local   ·   " + d["phase"],
            )
        )
        self.start.set_sensitive(d.get("start", False))
        self.stop.set_sensitive(d.get("stop", False))
        self.canvas.queue_draw()

    def action(self, b):
        if self.win.busy:
            return
        action = "start" if b == self.start else "stop"
        if action == "stop":
            dlg = Gtk.MessageDialog(
                transient_for=self.win,
                modal=True,
                message_type=Gtk.MessageType.WARNING,
                text="Stop local inference?",
            )
            dlg.format_secondary_text(
                "Last observed state — "
                + self.data["phase"]
                + ". Any active request will be interrupted. Web chat and CCR will lose access until you start the server again."
            )
            dlg.add_button("Cancel", Gtk.ResponseType.CANCEL)
            dlg.add_button("Stop server", Gtk.ResponseType.OK)
            dlg.set_default_response(Gtk.ResponseType.CANCEL)
            response = dlg.run()
            dlg.destroy()
            if response != Gtk.ResponseType.OK:
                return
        if not self.data.get(action):
            return
        self.win.busy = True
        self.win.stack.set_sensitive(False)
        self.phase.set_text("STARTING…" if action == "start" else "STOPPING…")

        def launch():
            if self.pending:
                return True
            self.request(action)
            return False

        GLib.timeout_add(50, launch)

    def draw(self, w, c):
        width, h = w.get_allocated_width(), w.get_allocated_height()
        d = self.data
        used, cap = d.get("used"), d.get("capacity")

        def number(v):
            return f"{v:,}" if v is not None else "—"

        top = min(166, h * 0.38)
        rect(c, 0, 0, width, top, 16, PANEL, edge=BORDER)
        middle = width * 0.65
        text(c, 24, 29, "CONTEXT WINDOW", 12, SUB, True)
        text(c, 24, 66, number(used) + "  /  " + number(cap) + " tokens", 26, INK, True)
        text(c, middle - 24, 65, f"{100 * used / cap:.2f}%" if cap else "—", 20, MINT, True, 1)
        rect(c, 24, top - 35, middle - 48, 9, 4, BORDER)
        if used and cap:
            rect(c, 24, top - 35, max(2, (middle - 48) * min(1, used / cap)), 9, 1, MINT)
        line(c, middle, 21, middle, top - 21)
        text(c, middle + 26, 29, "CACHED TOKENS", 12, BLUE, True)
        text(c, middle + 26, 66, number(d.get("reuse")), 26, INK, True)
        text(c, middle + 26, top - 25, "Reused prefix  /  last observed request", 13, SUB)
        y = top + 14
        size = (width - 14) / 2
        now = time.monotonic()
        for i, (name, k) in enumerate([("PREFILL", IRIS), ("GENERATION", MINT)]):
            x = i * (size + 14)
            rect(c, x, y, size, h - y, 16, PANEL, edge=BORDER)
            statusdot(c, x + 27, y + 28, k)
            text(c, x + 44, y + 33, name, 13, k, True)
            rate = d.get("rates", [None, None])[i]
            text(c, x + 22, y + 78, ("—" if rate is None else f"{rate:.1f}") + " tok/s", 29, INK, True)
            text(
                c,
                x + size - 22,
                y + 76,
                "Last sample" if rate is not None else "Awaiting samples",
                13,
                SUB,
                False,
                1,
            )
            values = [None] * 60
            for t, r in self.history:
                age = int(now - t)
                if age < 60:
                    values[59 - age] = r[i]
            chart(
                c,
                x + 24,
                y + 102,
                size - 48,
                max(12, h - y - 146),
                [values],
                [k],
                max([1] + [v for v in values if v]) * 1.15,
            )
            text(c, x + 24, h - 17, "60 s ago", 12, DIM)
            text(c, x + size - 24, h - 17, "Now", 12, DIM, False, 1)


class Center(Gtk.Window):
    def __init__(self):
        super().__init__(title="VegaRevive  ·  Astra")
        self.set_default_size(1232, 688)
        self.set_size_request(998, 580)
        self.connect("delete-event", lambda *_: self.busy)
        self.set_icon_from_file(str(Path(__file__).with_name("astra.svg")))
        self.set_position(Gtk.WindowPosition.CENTER)
        self.connect("destroy", Gtk.main_quit)
        self.t = Telemetry()
        bar = Gtk.HeaderBar(show_close_button=True)
        logo = Gtk.DrawingArea()
        logo.set_size_request(265, 50)

        def brand(w, c):
            mark(c, 4, 6)
            text(c, 59, 31, "VegaRevive", 21, INK, True)
            text(c, 191, 30, "ASTRA", 12, MINT, True, 0, True)

        logo.connect("draw", brand)
        bar.pack_start(logo)
        nav = box(False, 4)
        bar.set_custom_title(nav)
        self.tabs = []
        for idx, name in enumerate(["Monitor", "Settings", "Inference"]):
            b = Gtk.ToggleButton(label=name)
            b.set_size_request(112, 36)
            b.set_valign(Gtk.Align.CENTER)
            add(nav, b)
            b.connect("clicked", self.select, idx)
            self.tabs.append(b)
        self.status = label("●   LIVE   /   1 s", "cool", "small")
        bar.pack_end(self.status)
        self.set_titlebar(bar)
        self.stack = Gtk.Stack()
        self.add(self.stack)
        self.screen = Gtk.DrawingArea()
        self.screen.connect("draw", self.t.draw)
        self.stack.add_named(self.screen, "view")
        self.busy = False
        self.build_form()
        self.infer = Inference(self)
        GLib.timeout_add(1000, self.tick)

    def tick(self):
        try:
            self.t.poll()
            m = self.t.mon
            err = None
            if not m.fan_rpm or m.fan_rpm < 2000:
                err = "FAN WARNING"
            for i, d in enumerate(m.cards):
                if None in (d.watts, d.cap_w, d.gpu_c, d.hot_c, d.hbm_c):
                    err = "SENSOR MISSING"
                elif d.temp_warn() or d.watts >= [109, 250][i]:
                    err = "GPU LIMIT"
            if self.t.cpu.temp is None:
                err = "CPU SENSOR"
            elif self.t.cpu.crit and self.t.cpu.temp >= self.t.cpu.crit - 10:
                err = "CPU TEMP"
            self.screen.queue_draw()
            for i, status in enumerate(self.clock_status):
                table = _read_s(hw.device(i) / "pp_dpm_sclk")
                current = next(
                    (
                        row.split()[1]
                        for row in (table or "").splitlines()
                        if "*" in row and len(row.split()) >= 2
                    ),
                    "—",
                )
                status.set_text(
                    current.replace("Mhz", " MHz") + " active   ·   " + ("1500 MHz factory ceiling")
                )
            self.fanlabel.set_text(fmt(m.fan_rpm, " RPM") + "   /   " + fmt(self.t.pwm, "% PWM"))
            self.cpulabel.set_text(
                fmt(self.t.cpu.temp, "°C") + "   /   " + fmt(self.t.cpu.crit, "°C critical")
            )
        except Exception as error:
            err = "CHECK SENSORS"
            print(error, file=sys.stderr)
        self.status.set_text("●   " + (err or "LIVE   /   1 s"))
        self.status.get_style_context().remove_class("error")
        if err:
            styled(self.status, "error")
        return True

    def select(self, widget, n):
        if getattr(self, "selecting", False):
            return
        self.selecting = True
        for j, t in enumerate(self.tabs):
            t.set_active(n == j)
        self.stack.set_visible_child_name(["view", "settings", "inference"][n])
        if n == 2:
            self.infer.poll()
        if n == 1 and not self.busy:
            self.reload()
        self.selecting = False

    def build_form(self):
        page = box(True, 13)
        page.set_border_width(22)
        sc = Gtk.ScrolledWindow()
        sc.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        sc.add(page)
        self.stack.add_named(sc, "settings")
        title = add(page, box())
        add(title, label("Hardware settings", "heading"), True)
        add(title, label("X99-A   /   Runtime settings   ·   Reset on reboot", "sub"))
        pair = add(page, box(False, 16))
        pair.set_homogeneous(True)
        self.power = []
        self.clocks = []
        self.clock_status = []
        for i, name in enumerate(("Brown MI25", "Green MI25")):
            accent = ["warm", "cool"][i]
            card = add(pair, styled(box(True, 8), "card"), True)
            head = add(card, box())
            add(head, label(name, "heading", accent), True)
            add(head, label("OEM  " + str(hw.OEM[i]) + " W", "small", accent))
            add(card, label("Board power cap", "note"))
            row, s = slider(1, hw.OEM[i], " W", accent)
            self.power.append(s)
            add(card, row)
            line1 = add(card, box())
            add(line1, label("GPU clock ceiling", "note"), True)
            cb = Gtk.ComboBoxText()
            cb.append("0", "Automatic  ·  1500 MHz")
            for mhz in reversed(hw.clocks(i)[:-1]):
                cb.append(str(mhz), str(mhz) + " MHz")
            self.clocks.append(add(line1, cb))
            self.clock_status.append(add(card, label("", "sub")))
            add(
                card,
                label("Qwen stop at " + str([109, 250][i]) + " W", "sub"),
            )
        bottom = add(page, box(False, 16))
        bottom.set_homogeneous(True)
        fan = add(bottom, styled(box(True, 9), "card"), True)
        h = add(fan, box())
        add(h, label("Shared cooling", "heading", "cool"), True)
        self.fanlabel = add(h, label("", "sub"))
        add(fan, label("Wathai   /   CHA_FAN3   ·   Minimum fan speed", "note"))
        row, self.floor = slider(35, 100, "%", "cool")
        add(fan, row)
        add(fan, label("Automatic curve follows the hottest of six GPU sensors.", "sub"))
        add(fan, label("35% at 30°C   ·   60% at 50°C   ·   Full speed at 65°C", "sub"))
        cpu = add(bottom, styled(box(True, 9), "card"), True)
        h = add(cpu, box())
        add(h, label(self.t.cpu.name, "heading", "lilac"), True)
        self.cpulabel = add(h, label("", "sub"))
        add(cpu, label("Intel P-state   /   Maximum performance", "note"))
        row, self.limit = slider(max(1, hw.number(hw.CPU / "min_perf_pct")), 100, "%", "lilac")
        add(cpu, row)
        row = add(cpu, box())
        add(row, label("Intel Turbo Boost", "note"), True)
        self.turbo = add(row, Gtk.Switch())
        add(cpu, label("Factory boost range only   ·   No voltage or multiplier changes", "sub"))
        add(
            page,
            label(
                "GPU changes require idle cards. If Qwen is idle, you can pause it for the change and resume it afterward.",
                "sub",
            ),
        )
        self.message = add(page, label("", "note"))
        self.message.set_line_wrap(True)
        row = box()
        page.pack_end(row, False, False, 0)
        add(row, button("Reload", lambda _: self.reload()))
        add(row, button("Stage defaults", lambda _: self.populate(hw.DEFAULTS)))
        add(row, label(""), True)
        self.applybtn = add(row, styled(button("Apply settings", self.apply), "apply"))
        self.tick()

    def populate(self, cfg):
        for i in range(2):
            self.power[i].set_value(cfg[i * 2])
            self.clocks[i].set_active_id(str(cfg[i * 2 + 1]))
        self.floor.set_value(cfg[4])
        self.limit.set_value(cfg[5])
        self.turbo.set_active(bool(cfg[6]))
        self.message.set_text(
            "Only Apply settings changes hardware. Administrator authentication required."
        )

    def reload(self):
        try:
            self.old = hw.snapshot()
            self.populate(self.old)
            if -1 in self.old:
                raise ValueError("External manual DPM detected. Restore Auto first.")
            self.applybtn.set_sensitive(Path(HELPER).is_file())
            if not Path(HELPER).is_file():
                self.message.set_text("Monitor only. The administrator helper is missing.")
        except Exception as e:
            self.applybtn.set_sensitive(False)
            self.message.set_text(str(e))

    def apply(self, b):
        if self.busy:
            return
        cfg = tuple(
            v
            for i in range(2)
            for v in [int(self.power[i].get_value()), int(self.clocks[i].get_active_id())]
        )
        cfg += int(self.floor.get_value()), int(self.limit.get_value()), int(self.turbo.get_active())
        if cfg == self.old:
            self.message.set_text("No changes to apply.")
            return
        need_pause = cfg[:4] != self.old[:4] and active()
        fields = [
            "Brown cap (W)",
            "Brown clock (MHz)",
            "Green cap (W)",
            "Green clock (MHz)",
            "Minimum fan (%)",
            "CPU maximum (%)",
            "Turbo Boost",
        ]

        def value(i, x):
            if i in (1, 3) and not x:
                return "Auto"
            if i == 6:
                return ("Off", "On")[x]
            return str(x)

        msg = "\n".join(
            f"{fields[i]}     {value(i, a)}  →  {value(i, b)}"
            for i, (a, b) in enumerate(zip(self.old, cfg))
            if a != b
        )
        if need_pause:
            msg += "\n\nThis will restart idle Qwen Local and clear its prompt cache. Active requests block the change."
        dlg = Gtk.MessageDialog(
            transient_for=self,
            modal=True,
            message_type=Gtk.MessageType.QUESTION,
            buttons=Gtk.ButtonsType.CANCEL,
            text="Apply these settings until reboot?",
        )
        dlg.format_secondary_text(msg)
        dlg.add_button("Apply", Gtk.ResponseType.OK)
        answer = dlg.run()
        dlg.destroy()
        if answer != Gtk.ResponseType.OK:
            return
        self.busy = True
        self.stack.set_sensitive(False)
        self.message.set_text("Checking hardware and waiting for authentication…")
        threading.Thread(target=self.commit, args=(self.old, cfg, need_pause), daemon=False).start()

    def commit(self, old, cfg, pause):
        stopped = False
        msg = ""
        try:
            if pause:
                import json
                import urllib.request

                base = Path(
                    subprocess.check_output(
                        [
                            "systemctl",
                            "--user",
                            "show",
                            "qwen3268",
                            "-p",
                            "WorkingDirectory",
                            "--value",
                        ],
                        text=True,
                    ).strip()
                )
                key = (base / "chat3268.key").read_text().strip()
                req = urllib.request.Request(
                    "http://127.0.0.1:8080/slots", headers={"Authorization": "Bearer " + key}
                )
                with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(
                    req, timeout=3
                ) as response:
                    if any(x["is_processing"] for x in json.load(response)):
                        raise RuntimeError("Qwen is busy. Finish the request before applying.")
                subprocess.run(["systemctl", "--user", "stop", "qwen3268"], check=True)
                stopped = True
            r = subprocess.run(["pkexec", HELPER, *map(str, old + cfg)], text=True, capture_output=True)
            msg = (
                "Authentication canceled."
                if r.returncode == 126
                else (r.stderr or r.stdout or "Authorization failed.").strip()[:250]
            )
        except Exception as e:
            msg = str(e)
        finally:
            if stopped:
                rc = subprocess.call(["systemctl", "--user", "start", "qwen3268"])
                msg += "   Qwen restarting." if rc == 0 else "   Qwen restart failed."
            GLib.idle_add(self.done, msg)

    def done(self, msg):
        self.busy = False
        self.stack.set_sensitive(True)
        self.reload()
        self.message.set_text(msg)
        return False


def active():
    return subprocess.call(["systemctl", "--user", "is-active", "--quiet", "qwen3268"]) == 0


if __name__ == "__main__":
    GLib.set_prgname("vegarevive-astra")
    css = Gtk.CssProvider()
    css.load_from_data(STYLE.encode())
    Gtk.StyleContext.add_provider_for_screen(
        Gdk.Screen.get_default(), css, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION
    )
    win = Center()
    win.show_all()
    win.select(None, 1 if "--settings" in sys.argv else 2 if "--inference" in sys.argv else 0)
    Gtk.main()
