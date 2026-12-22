#!/usr/bin/env python3
"""Guarded local Qwen server and terminal client."""

import hashlib
import json
import os
import re
import subprocess
import subprocess as sp
import sys
import tempfile
import time
import urllib.request as http
import urllib.request as u
from pathlib import Path as P

root = P(__file__).resolve().parent
os.chdir(root)
if not __debug__:
    sys.exit("Python optimization disables placement checks")
keyfile = root / "chat3268.key"
url = "http://127.0.0.1:8080"
if sys.argv[1:2] != ["--internal-worker"]:
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--serve", action="store_true")
    parser.add_argument("prompt", nargs="?")
    options = parser.parse_args()
    if not options.serve:
        if not keyfile.exists():
            sys.exit("Start the Qwen Local desktop launcher first.")
        messages = []
        while True:
            try:
                prompt = options.prompt if options.prompt is not None else input("You > ")
            except (EOFError, KeyboardInterrupt):
                break
            if prompt in ("/exit", "/quit"):
                break
            if prompt == "/clear":
                messages.clear()
            elif prompt.strip():
                messages.append(dict(role="user", content=prompt))
                req = http.Request(
                    url + "/v1/chat/completions",
                    json.dumps(dict(model="qwen-local", messages=messages, stream=True)).encode(),
                    headers={
                        "Authorization": "Bearer " + keyfile.read_text().strip(),
                        "Content-Type": "application/json",
                    },
                )
                answer = ""
                try:
                    with http.urlopen(req, timeout=1200) as response:
                        for line in response:
                            if not line.startswith(b"data: ") or line.strip() == b"data: [DONE]":
                                continue
                            part = json.loads(line[6:])["choices"][0]["delta"].get("content") or ""
                            print(part, end="", flush=True)
                            answer += part
                    print()
                    messages.append(dict(role="assistant", content=answer))
                except OSError as exc:
                    sys.exit(f"Check Qwen Local service ({exc})")
            if options.prompt is not None:
                break
        sys.exit()
    os.umask(0o077)
    if (root / "STOP").exists() or subprocess.call(
        ["pgrep", "-x", "llama-server"], stdout=subprocess.DEVNULL
    ) != 1:
        sys.exit("STOP file present or llama-server already running")
    subprocess.run(["systemctl", "is-active", "--quiet", "vr-wathai"], check=True)
    if not keyfile.exists():
        with keyfile.open("x") as f:
            f.write(os.urandom(24).hex() + "\n")
    for name in list(os.environ):
        if name.startswith(("LLAMA_", "GGML_")):
            os.environ.pop(name)
    os.environ.update(VR_CTX="65536", VR_TEST_TOKENS="4352", VR_BATCH="8")
    stage = "chat-" + str(time.time_ns())
    args = [
        "q4",
        "01",
        "1",
        "lookup",
        "-ts",
        "119,291",
        "-ot",
        "^output.*=CPU",
        "--alias",
        "qwen-local",
        "--offline",
        "--no-ui-mcp-proxy",
    ]
    import json
    import signal
    import subprocess
    import sys
    import threading
    import time

    from control.thermal import ControlError, KernelFaultMonitor, supervise

    root = P(__file__).resolve().parent
    import os

    out = root / stage
    out.mkdir(mode=0o700)
    stop = threading.Event()
    for sig in [signal.SIGINT, signal.SIGTERM]:
        signal.signal(sig, lambda *_: stop.set())

    def canceled():
        return stop.is_set() or (root / "STOP").exists()

    (fan,) = [
        p.parent for p in P("/sys/class/hwmon").glob("*/name") if p.read_text().strip() == "nct6791"
    ]

    def val(h, n):
        return int((h / n).read_text())

    spec = {"03": (1, 110), "06": (0, 260)}

    def addr(slot):
        return "0000:" + slot + ":00.0"

    dev = {i: P("/sys/bus/pci/devices") / addr(i) for i in spec}
    hw = {i: next((p / "hwmon").glob("hwmon*")) for i, p in dev.items()}

    # Only approved lower limits are accepted, fixed for the session.
    from runpy import run_path

    approved = run_path("/usr/local/lib/vegarevive-astra/settings.py")["approved"]()
    for slot, (watts, mode) in approved.items():
        if not 1 <= watts <= spec[slot][1]:
            raise ControlError("Invalid startup cap")
        spec[slot] = (spec[slot][0], watts)

    class Guard:
        maximum_age_s = 2

        def __init__(self, i):
            self.peer = KernelFaultMonitor(
                addr("06"),
                execute=lambda cmd, **kw: subprocess.run(
                    ["-k" if x == "--kernel" else x for x in cmd], **kw
                ),
            )
            self.monitor = KernelFaultMonitor(
                addr(i),
                execute=lambda cmd, **kw: subprocess.run(
                    ["-k" if x == "--kernel" else x for x in cmd], **kw
                ),
            )
            self.next = 0
            self.file = (out / (i + ".jsonl")).open("x")

        def sample(self):
            now = time.monotonic()
            r = dict(
                t=now,
                rpm=val(fan, "fan4_input"),
                mode=val(fan, "pwm4_enable"),
                pwm=val(fan, "pwm4"),
                faults=[],
            )
            for i, p in dev.items():
                h = hw[i]
                if (
                    (h / "name").read_text().strip() != "amdgpu"
                    or (p / "driver").resolve().name != "amdgpu"
                    or [(h / f"temp{n}_label").read_text().strip() for n in (1, 2, 3)]
                    != ["edge", "junction", "mem"]
                ):
                    raise ControlError("device changed")
                r[i] = [
                    val(h, n)
                    for n in ("temp1_input", "temp2_input", "temp3_input", "power1_input", "power1_cap")
                ] + [val(p, "gpu_busy_percent")]
                r[i + "mem"] = val(p, "mem_info_vram_used")
                r[i + "clocks"] = [val(h, n) for n in ("freq1_input", "freq2_input", "in0_input")]
                if (p / "power_dpm_force_performance_level").read_text().strip() != approved[i][1]:
                    raise ControlError("DPM changed")
            if now >= self.next:
                r["faults"] = self.monitor.sample() + self.peer.sample()
                if (
                    subprocess.check_output(["systemctl", "is-active", "vr-wathai"], timeout=1).strip()
                    != b"active"
                ):
                    raise ControlError("fan service")
                self.next = now + 0.8
            print(json.dumps(r), file=self.file, flush=True)
            return r

        def check(self, r, now):
            if (
                now - r["t"] > 1
                or r["faults"]
                or r["rpm"] < 2000
                or r["mode"] != 1
                or not 89 <= r["pwm"] <= 255
            ):
                raise ControlError(str(r))
            for i, (_, cap) in spec.items():
                a, b, c, w, m, u = r[i]
                if i == "03" and w >= 109000000:
                    raise ControlError("109W study stop " + str(r))
                if w >= {"03": 109000000, "06": 250000000}[i]:
                    raise ControlError("batch sweep near-limit stop " + i + " " + str(r))
                if not (
                    1000 <= min(a, b, c)
                    and max(a, b, c) < 70000
                    and 0 <= w <= m == cap * 1000000
                    and 0 <= u <= 100
                ):
                    raise ControlError(str(r))
            return r

    env = dict(
        os.environ,
        LD_LIBRARY_PATH=str(root / "runtime"),
        VK_DRIVER_FILES="/usr/share/vulkan/icd.d/radeon_icd.json",
    )
    g = Guard("03")
    cmd = [sys.executable, __file__, "--internal-worker", str(out), *args]
    r = supervise(
        cmd,
        14400,
        g.sample,
        g,
        out,
        canceled=canceled,
        poll_s=0.1,
        workload_env=env,
        output_limit=1024 * 1024,
    )
    r.pop("recent_samples", None)
    (out / "report.json").write_text(json.dumps(r))
    print(stage, r["status"], r["failure"], r["result"], r["cleanup"], flush=True)
    sys.exit(
        0
        if r["status"] in ("PASS", "CANCELED")
        and r["cleanup"]["status"] == "PASS"
        and not g.monitor.sample()
        and not g.peer.sample()
        else 1
    )
sys.argv.pop(1)

root = P(__file__).resolve().parent
out, kind, device, ub, profile, *extra = sys.argv[1:]
out = P(out)
limit = int(os.environ["VR_CTX"])
test_limit = int(os.environ.get("VR_TEST_TOKENS", limit))
batch = int(os.environ["VR_BATCH"])
assert 1 <= int(ub) <= batch <= limit and 2048 <= test_limit <= limit
assert limit in (16384, 32768, 65536) and profile == "lookup" and kind == "q4" and device == "01"
if os.getppid() != int(os.environ["VEGAREVIVE_WATCHDOG_PID"]):
    raise SystemExit(2)
shards = sorted(root.glob("Qwen4-35B-A3B-Q4_K_M-*-of-00003.gguf"))
assert len(shards) == 3 and all(P(str(f) + ".verified").is_file() for f in shards)
model = shards[0]
projector = root / "mmproj-Qwen4-35B-A3B-Q8_0.gguf"
with projector.open("rb") as pf:
    assert (
        hashlib.file_digest(pf, "sha256").hexdigest()
        == "a9a7a9f782a7865bf7df063814d0c7914d4c726979c397f9bcad7bd8a79cc491"
    )
port = 8080
devices = ",".join("Vulkan" + x for x in device)
argv = [
    str(root / "runtime/llama-server"),
    "-m",
    str(model),
    "-dev",
    devices,
    "-c",
    str(limit),
    "-np",
    "1",
    "-ub",
    ub,
    "-b",
    str(batch),
    "-t",
    "8",
    "-tb",
    "12",
    "--host",
    "127.0.0.1",
    "--port",
    str(port),
    "--no-warmup",
    "--webui",
    "--mmproj",
    str(projector),
    "--no-mmproj-offload",
    "--no-context-shift",
    "-cram",
    "0",
    "-sm",
    "layer" if len(device) > 1 else "none",
    "-fitt",
    "768",
]
if len(device) > 1 and "-ts" not in extra:
    argv += ["-ts", "1,1"]
os.environ["LLAMA_API_KEY"] = keyfile.read_text().strip()
argv += ["-lv", "5"] + extra
(out / "args.json").write_text(json.dumps(argv))


def call(route, data=None, timeout=2600):
    r = u.Request(
        "http://127.0.0.1:" + str(port) + "/" + route,
        data=json.dumps(data).encode() if data is not None else None,
        headers={
            "Authorization": "Bearer " + os.environ["LLAMA_API_KEY"],
            "Content-Type": "application/json",
        },
    )
    try:
        with u.urlopen(r, timeout=timeout) as f:
            return json.load(f)
    except u.HTTPError as e:
        if e.code != 503:
            print(e.read()[:500], file=sys.stderr)
        raise


def mark(event):
    with (out / "events").open("a") as f:
        print(time.monotonic(), event, file=f)


with tempfile.TemporaryFile(mode="w+") as f:
    mark("loading")
    p = sp.Popen(argv, stdout=sp.PIPE, stderr=sp.STDOUT)
    import threading

    capture = threading.Event()
    capture.set()

    def drain():
        for line in p.stdout:
            if capture.is_set():
                f.write(line.decode(errors="replace"))
                f.flush()

    threading.Thread(target=drain, daemon=True).start()
    try:
        for _ in range(1800):
            if p.poll() is not None:
                raise RuntimeError(p.returncode)
            try:
                call("health", timeout=0.5)
                break
            except OSError:
                time.sleep(0.15)
        else:
            raise TimeoutError()
        mark("ready")
        props = call("props")
        ctx = props["default_generation_settings"]["n_ctx"]
        assert ctx == limit, ctx
        capture.clear()
        f.seek(0)
        log = f.read()
        for dev in devices.split(","):
            pci = {"Vulkan0": "0000:03:00.0", "Vulkan1": "0000:06:00.0"}[dev]
            assert any(
                ("using device " + dev + " ") in line and pci in line for line in log.splitlines()
            ), pci
            assert any(
                dev in line and "model buffer" in line and re.search(r"[1-9]", line.split("=")[-1])
                for line in log.splitlines()
            ), dev
        if len(device) == 1:
            assert "using device Vulkan" + str(1 - int(device)) + " " not in log
        result = {"context": ctx, "devices": devices}
        mapping = {
            int(i): dev for i, dev in re.findall(r"layer\s+(\d+) assigned to device (Vulkan[01])", log)
        }
        assert all(mapping[i] == ("Vulkan0" if i < 12 else "Vulkan1") for i in range(40))
        assert re.search(r"tensor output\.weight .*buffer type overridden to Vulkan_Host", log)
        result["blocks"] = [12, 28]
        for field, n in [("n_batch", batch), ("n_ubatch", int(ub))]:
            values = re.findall(r"llama_context: " + field + r"\s+= (\d+)", log)
            assert values and int(values[-1]) == n, (field, values, n)
            result[field] = n
        (root / "chat-ready").write_text(str(p.pid))
        raise SystemExit(p.wait())
    finally:
        (root / "chat-ready").unlink(missing_ok=True)
        if p.poll() is None:
            p.terminate()
        try:
            p.wait(6)
        except sp.TimeoutExpired:
            p.kill()
            p.wait()
