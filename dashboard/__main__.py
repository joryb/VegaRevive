"""Serve local telemetry on loopback using the same inventory as the CLI."""

import argparse
from collections import deque
from hmac import compare_digest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import re
import secrets
from threading import Lock
from time import time

from control.simulation import SyntheticGPU
from control.sysfs import ControlError, inventory
from .research import snapshot as research_snapshot
from control.platform import windows_report
from .compute import History, jobs as job_view
from .platform import overview as platform_overview, models as model_inventory
from .hardware import overview as hardware_overview, configuration as hardware_configuration

HTML = """<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>VegaRevive Control Center</title>
<link rel="stylesheet" href="/style.css">
<h1>VegaRevive Control Center</h1>
<main id="devices" aria-live="polite">Reading AMDGPU interfaces…</main>
<section><h2>Firmware and qualification</h2><pre id="research">Loading research results…</pre></section>
<section id="windows-panel" hidden><h2>Imported Windows observations</h2><pre id="windows-evidence"></pre></section>
<section><h2>Runtime and platform</h2><pre id="platform">Loading capability matrix…</pre></section>
<section><h2>Hardware capabilities and tuning</h2><p>Phase 9 is offline-only. Reported driver ranges are not verified electrical limits.</p>
<button disabled title="Physical tuning is not authorized in Phase9">Apply hardware settings — disabled</button>
<pre id="hardware">Loading source-supported and unresolved controls…</pre></section>
<section><h2>AI model compatibility</h2><pre id="models">Loading model inventory…</pre></section>
<section><h2>Recorded telemetry</h2><p>Read-only observations; missing sensors stay unavailable.</p><pre id="history">No observations yet.</pre></section>
<section><h2>Compute queue</h2><pre id="jobs">Reading queue…</pre>
<p>GPU dispatch uses the attended CLI. Cancellation requires the configured local access token.</p></section>
<section id="simulation" hidden>
<h2>Synthetic GPU</h2>
<p>Simulated values and correctness results.</p>
<pre id="samples"></pre>
<form id="trial"><label>Local access token <input name="token" type="password" autocomplete="off" required></label>
<label>Workload <select name="workload"><option>compute</option><option>memory</option><option>inference</option></select></label>
<button>Run simulated trial</button></form>
<p id="result" role="status"></p>
</section>
<script src="/viewer.js"></script></html>"""
CSS = """body {background:#14191e;color:#e5ecf1;font:16px system-ui;margin:3rem auto;max-width:70rem;padding:0 1rem}
h1{font-size:clamp(1.5rem,5vw,3rem)} h2{font-size:1.2rem} article{border:1px solid #45535f;padding:1rem;margin:1rem 0}
dl{display:grid;grid-template-columns:minmax(10rem,1fr) 2fr;gap:.5rem}dd{margin:0;overflow-wrap:anywhere}
p,dt{color:#bcd0db}input,select,button{font:inherit;margin:.4rem}pre{overflow:auto}"""
SCRIPT = """
const root = document.getElementById("devices");
function row(list, label, value) {
  const term = document.createElement("dt"), detail = document.createElement("dd");
  term.textContent = label; detail.textContent = value ?? "Unavailable";
  list.append(term, detail);
}
function metrics(value, div, unit) {
  if (value == null || !/^-?\\d+$/.test(value)) return null;
  return (Number(value) / div).toLocaleString(undefined, {maximumFractionDigits: 2}) + " " + unit;
}
async function refresh() {
  try {
    const response = await fetch("/api/devices", {cache:"no-store"});
    if (!response.ok) throw new Error();
    const data = await response.json();
    const cards = data.devices.map(gpu => {
      const card = document.createElement("article"), heading = document.createElement("h2"), list = document.createElement("dl");
      const identity = gpu.identity, t = gpu.telemetry;
      heading.textContent = identity.bdf + " · " + identity.vendor + ":" + identity.device;
      row(list,"Driver",identity.driver); row(list,"VBIOS",identity.vbios_version);
      row(list,"GPU utilization", metrics(t.gpu_busy_percent,1,"%"));
      row(list,"Memory utilization",metrics(t.mem_busy_percent,1,"%"));
      row(list,"VRAM used",metrics(t.mem_info_vram_used,1073741824,"GiB"));
      row(list,"VRAM capacity",metrics(t.mem_info_vram_total,1073741824,"GiB"));
      row(list,"PCIe link",t.current_link_speed ? t.current_link_speed + " ×" + t.current_link_width : null);
      row(list,"Core states",gpu.interfaces.pp_dpm_sclk.text);
      row(list,"Memory controller states",gpu.interfaces.pp_dpm_mclk.text);
      row(list,"SoC states",gpu.interfaces.pp_dpm_socclk.text);
      for (const sensor of Object.values(gpu.hwmon)) {
        for (const [key,value] of Object.entries(sensor)) {
          if (/^temp[0-9]+_input$/.test(key)) row(list,sensor[key.replace("_input","_label")] || key,metrics(value,1000,"°C"));
          else if (/^power[0-9]+_(average|input|cap)$/.test(key)) row(list,key,metrics(value,1000000,"W"));
          else if (/^freq[0-9]+_input$/.test(key)) row(list,key,metrics(value,1000000,"MHz"));
          else if (/^in[0-9]+_input$/.test(key)) row(list,sensor[key.replace("_input","_label")] || key,metrics(value,1,"mV"));
          else if (/^(fan[0-9]+_input|pwm[0-9]+)$/.test(key)) row(list,key,value);
        }
      }
      row(list,"Tuning",gpu.tuning.clock_voltage_soc_fan_pp_table);
      card.append(heading,list); return card;
    });
    root.replaceChildren(...cards);
    if (!cards.length) root.textContent = "No AMD display-class PCI devices found.";
  } catch { root.textContent = "Telemetry unavailable."; }
  finally { window.setTimeout(refresh, 3000); }
}
refresh();
async function platformRefresh() {
  for (const [path,id] of [["/api/platform","platform"],["/api/hardware","hardware"],["/api/models","models"],["/api/history","history"]]) {
    try {
      const response = await fetch(path,{cache:"no-store"});
      if (!response.ok) throw new Error();
      document.getElementById(id).textContent = JSON.stringify(await response.json(),null,2);
    } catch { document.getElementById(id).textContent = "Observation unavailable."; }
  }
  window.setTimeout(platformRefresh,10000);
}
platformRefresh();
async function researchRefresh() {
  try {
    const response = await fetch("/api/research", {cache:"no-store"});
    if (!response.ok) throw new Error();
    const data = await response.json();
    document.getElementById("research").textContent = JSON.stringify(data, null, 2);
  } catch { document.getElementById("research").textContent = "Research evidence unavailable."; }
}
researchRefresh();
fetch("/api/jobs", {cache:"no-store"}).then(r => r.json()).then(data => {
  document.getElementById("jobs").textContent = JSON.stringify(data, null, 2);
}).catch(() => { document.getElementById("jobs").textContent = "Queue unavailable."; });
fetch("/api/windows", {cache:"no-store"}).then(async response => {
  if (!response.ok) return;
  const data = await response.json();
  document.getElementById("windows-panel").hidden = false;
  document.getElementById("windows-evidence").textContent = JSON.stringify(data, null, 2);
}).catch(() => {});
const trial = document.getElementById("trial");
async function refreshTrial() {
  const response = await fetch("/api/simulation", {cache:"no-store"});
  if (!response.ok) return;
  const data = await response.json();
  document.getElementById("simulation").hidden = false;
  document.getElementById("samples").textContent = JSON.stringify(data, null, 2);
}
refreshTrial().catch(() => {});
trial.addEventListener("submit", async event => {
  event.preventDefault();
  const result = document.getElementById("result");
  try {
    const response = await fetch("/api/simulation/trial", {
      method:"POST",
      headers:{"Content-Type":"application/json", "Authorization":"Bearer " + trial.elements.token.value},
      body:JSON.stringify({workload:trial.elements.workload.value})
    });
    if (!response.ok) throw new Error("Request rejected (" + response.status + ")");
    const data = await response.json();
    result.textContent = "Synthetic trial " + data.id + " · " + data.status;
    await refreshTrial();
  } catch (error) { result.textContent = error.message; }
  finally { trial.elements.token.value = ""; }
});
"""


class Simulation:
    def __init__(self, token):
        self.token = token
        self.gpu = SyntheticGPU("control-center")
        self.events = deque(maxlen=32)
        self.guard = Lock()

    def state(self):
        with self.guard:
            return {"scope": "synthetic_only", "gpu": self.gpu.identity,
                    "settings": self.gpu.state.copy(), "recent_trials": list(self.events)}

    def run(self, workload):
        with self.guard:
            result = {"id": secrets.token_hex(8), "timestamp": time(), "workload": workload,
                      **self.gpu.transaction(self.gpu.state, workload, 3)}
            self.events.append(result)
            return result


class Handler(BaseHTTPRequestHandler):
    def local_host(self):
        port = self.server.server_address[1]
        hosts = self.headers.get_all("Host", [])
        return len(hosts) == 1 and hosts[0] in (f"127.0.0.1:{port}", f"localhost:{port}")

    def do_GET(self):
        if not self.local_host():
            self.send_error(403)
            return
        routes = {"/": ("text/html", HTML), "/style.css": ("text/css", CSS),
                  "/viewer.js": ("text/javascript", SCRIPT)}
        if self.path == "/api/devices":
            observed = inventory()
            if getattr(self.server, "history", None): self.server.history.capture(observed)
            mime, content = "application/json", json.dumps(observed)
        elif self.path in ("/api/platform", "/api/diagnostics"):
            mime, content = "application/json", json.dumps(platform_overview())
        elif self.path == "/api/hardware":
            mime, content = "application/json", json.dumps(hardware_overview())
        elif self.path == "/api/models":
            mime, content = "application/json", json.dumps(model_inventory())
        elif self.path == "/api/history":
            history = getattr(self.server, "history", None)
            mime, content = "application/json", json.dumps(history.snapshot() if history else {"samples":[]})
        elif self.path == "/api/jobs":
            mime, content = "application/json", json.dumps(job_view(getattr(self.server, "job_queue", None)))
        elif self.path == "/api/windows" and getattr(self.server, "windows_snapshot", None):
            mime, content = "application/json", json.dumps(self.server.windows_snapshot)
        elif self.path == "/api/research":
            mime, content = "application/json", json.dumps(research_snapshot())
        elif self.path == "/api/simulation" and getattr(self.server, "simulation", None):
            mime, content = "application/json", json.dumps(self.server.simulation.state())
        elif self.path in routes:
            mime, content = routes[self.path]
        else:
            self.send_error(404)
            return
        self.send_content(mime, content)

    def do_POST(self):
        if self.path == "/api/hardware/preview":
            return self.hardware_preview()
        if self.path == "/api/runtime/select":
            return self.runtime_selection()
        if self.path == "/api/jobs/cancel":
            return self.cancel_job()
        sim = getattr(self.server, "simulation", None)
        if sim is None:
            self.send_error(501)
            return
        if (not self.local_host() or self.headers.get_all("Origin") != ["http://" + self.headers["Host"]] or
                (self.headers.get("Sec-Fetch-Site") not in (None, "same-origin"))):
            self.send_error(403)
            return
        if self.path != "/api/simulation/trial":
            self.send_error(404)
            return
        auth = self.headers.get_all("Authorization", [])
        if len(auth) != 1 or not compare_digest(auth[0].encode("latin-1"), b"Bearer " + sim.token):
            self.send_error(401)
            return
        lengths = self.headers.get_all("Content-Length", [])
        if (len(lengths) != 1 or self.headers.get("Transfer-Encoding") is not None or
                re.fullmatch(r"[1-9][0-9]{0,2}", lengths[0]) is None or
                self.headers.get_all("Content-Type") != ["application/json"]):
            self.send_error(400)
            return
        self.connection.settimeout(3)
        try:
            from control.admission import strict_json
            body = strict_json(self.rfile.read(int(lengths[0])))
            if (not isinstance(body, dict) or set(body) != {"workload"} or
                    body["workload"] not in ("compute", "memory", "inference")):
                raise ValueError("unknown simulated workload")
        except (OSError, ValueError, ControlError):
            self.send_error(400)
            return
        result = sim.run(body["workload"])
        self.log_message("simulation trial %s %s %s", result["id"], result["workload"], result["status"])
        self.send_content("application/json", json.dumps(result))

    def hardware_preview(self):
        token=getattr(self.server,'control_token',None)
        if token is None:self.send_error(501);return
        if (not self.local_host() or self.headers.get_all('Origin')!=['http://'+self.headers['Host']] or
                self.headers.get('Sec-Fetch-Site') not in (None,'same-origin')):
            self.send_error(403);return
        authorization=self.headers.get_all('Authorization',[])
        if len(authorization)!=1 or not compare_digest(authorization[0].encode('latin-1'),b'Bearer '+token):
            self.send_error(401);return
        length=self.headers.get_all('Content-Length',[])
        if (len(length)!=1 or not re.fullmatch(r'[1-9][0-9]{0,4}',length[0]) or int(length[0])>16384 or
                self.headers.get('Transfer-Encoding') is not None or self.headers.get_all('Content-Type')!=['application/json']):
            self.send_error(400);return
        self.connection.settimeout(3)
        try:
            from control.capabilities import decode
            body=decode(self.rfile.read(int(length[0])))
            result=hardware_configuration(body)
        except (OSError,ValueError,KeyError,TypeError,ControlError):self.send_error(400);return
        self.log_message('offline hardware preview; no settings applied or persisted')
        self.send_content('application/json',json.dumps(result,allow_nan=False))

    def runtime_selection(self):
        token=getattr(self.server,"control_token",None)
        if token is None:self.send_error(501);return
        if not self.local_host() or self.headers.get_all("Origin") != ["http://"+self.headers["Host"]]:
            self.send_error(403);return
        auth=self.headers.get_all("Authorization",[])
        if len(auth)!=1 or not compare_digest(auth[0].encode("latin-1"),b"Bearer "+token):
            self.send_error(401);return
        length=self.headers.get_all("Content-Length",[])
        if (len(length)!=1 or not re.fullmatch(r"[1-9][0-9]{0,3}",length[0]) or int(length[0])>2048 or
                self.headers.get_all("Content-Type") != ["application/json"] or self.headers.get("Transfer-Encoding")):
            self.send_error(400);return
        self.connection.settimeout(3)
        try:
            from control.admission import strict_json
            from compute.runtime import select,discover
            body=strict_json(self.rfile.read(int(length[0])))
            if not isinstance(body,dict) or set(body)-{"runtime","bdf","allow_cpu","experimental","exclude"}:raise ValueError("invalid selection preview")
            result=select(discover(),body.get("runtime","auto"),bdf=body.get("bdf"),allow_cpu=body.get("allow_cpu",False),
                          experimental=body.get("experimental",False),exclude=body.get("exclude",[]))
            result.update(action="selection_preview_only",configuration_persisted=False,hardware_write_authority=False)
        except (OSError,ValueError,TypeError,ControlError):self.send_error(400);return
        self.log_message("runtime selection preview; no hardware configuration applied")
        self.send_content("application/json",json.dumps(result))

    def cancel_job(self):
        token = getattr(self.server, "job_token", None)
        queue = getattr(self.server, "job_queue", None)
        if token is None or queue is None:
            self.send_error(501); return
        if not self.local_host() or self.headers.get_all("Origin") != ["http://" + self.headers["Host"]]:
            self.send_error(403); return
        authorization = self.headers.get_all("Authorization", [])
        if len(authorization) != 1 or not compare_digest(authorization[0].encode("latin-1"), b"Bearer " + token):
            self.send_error(401); return
        length = self.headers.get_all("Content-Length", [])
        if (len(length) != 1 or re.fullmatch(r"[1-9][0-9]{0,2}", length[0]) is None
                or self.headers.get("Transfer-Encoding") is not None or self.headers.get_all("Content-Type") != ["application/json"]):
            self.send_error(400); return
        self.connection.settimeout(3)
        try:
            from control.admission import strict_json
            body = strict_json(self.rfile.read(int(length[0])))
            if set(body) != {"job"} or not isinstance(body["job"],str): raise ValueError("only an existing job ID is accepted")
            result = queue.cancel(body["job"])
        except (OSError,ValueError,ControlError):
            self.send_error(400); return
        self.log_message("requested cancellation of registered job %s", body["job"])
        self.send_content("application/json",json.dumps(result))

    def send_content(self, mime, content):
        body = content.encode()
        self.send_response(200)
        self.send_header("Content-Type", mime + "; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Security-Policy",
                         "default-src 'none'; script-src 'self'; style-src 'self'; connect-src 'self'; frame-ancestors 'none'")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(body)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--windows-report", type=Path, help="import historical read-only Windows diagnostics")
    parser.add_argument("--queue-directory", type=Path, help="view an existing cooperative compute queue")
    parser.add_argument("--control-token-file",type=Path,help="enable authenticated runtime selection previews only")
    parser.add_argument("--job-token-file", type=Path, help="enable authenticated cancellation of existing jobs")
    parser.add_argument("--simulation-token-file", type=Path,
                        help="enable synthetic trials with a local 64-character hex token")
    args = parser.parse_args()
    if not 1 <= args.port <= 65535:
        parser.error("port must be between 1 and 65535")
    if args.simulation_token_file and os.name != "posix":
        parser.error("authenticated simulation currently requires POSIX token-file ownership checks")
    if args.queue_directory and os.name != "posix": parser.error("attended queue management currently requires Linux")
    if args.job_token_file and not args.queue_directory: parser.error("job token requires a configured queue")
    with ThreadingHTTPServer(("127.0.0.1", args.port), Handler) as server:
        server.history = History()
        if args.control_token_file:
            if os.name != "posix":parser.error("authenticated previews require POSIX token ownership checks in this release")
            from control.admission import regular_file,bounded_bytes
            with regular_file(args.control_token_file) as handle:
                info=os.fstat(handle.fileno())
                if info.st_uid!=os.getuid() or info.st_mode & 0o077:raise ValueError("owner-only control token required")
                token=bounded_bytes(handle,65).rstrip(b"\n")
            if not re.fullmatch(rb"[0-9a-f]{64}",token):raise ValueError("64-character hex control token required")
            server.control_token=token
        if args.queue_directory:
            from control.engine import Queue
            from validation.stock import document
            try:
                state = document(args.queue_directory / "queue.json")
                server.job_queue = Queue(args.queue_directory, simulation=state["simulation"])
                if args.job_token_file:
                    from control.admission import regular_file, bounded_bytes
                    with regular_file(args.job_token_file) as handle:
                        info = os.fstat(handle.fileno())
                        if info.st_uid != os.getuid() or info.st_mode & 0o077: raise ValueError("token file requires owner-only permissions")
                        server.job_token = bounded_bytes(handle,65).rstrip(b"\n")
                    if not re.fullmatch(rb"[0-9a-f]{64}",server.job_token): raise ValueError("64-character hex token required")
            except (OSError,ValueError,ControlError,KeyError) as exc: parser.error(str(exc))
        if args.windows_report:
            try:
                server.windows_snapshot = windows_report(args.windows_report)
            except (OSError, ValueError) as exc:
                parser.error(str(exc))
        if args.simulation_token_file:
            from control.admission import bounded_bytes, regular_file
            try:
                with regular_file(args.simulation_token_file) as handle:
                    info = os.fstat(handle.fileno())
                    if info.st_uid != os.getuid() or info.st_mode & 0o077:
                        raise ValueError("token file requires owner-only permissions")
                    token = bounded_bytes(handle, 65).rstrip(b"\n")
                if not re.fullmatch(rb"[0-9a-f]{64}", token):
                    raise ValueError("expected a 64-character hexadecimal token")
                server.simulation = Simulation(token)
            except (OSError, ValueError, ControlError) as exc:
                parser.error(str(exc))
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
