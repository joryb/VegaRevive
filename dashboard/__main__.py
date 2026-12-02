"""Serve local telemetry on loopback using the same inventory as the CLI."""

import argparse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json

from control.sysfs import inventory

HTML = """<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>VegaRevive Control Center</title>
<link rel="stylesheet" href="/style.css">
<h1>VegaRevive Control Center</h1>
<p>Local telemetry · Runtime experiments use the local CLI.</p>
<main id="devices" aria-live="polite">Reading AMDGPU interfaces…</main>
<script src="/viewer.js"></script></html>"""
CSS = """body {background:#14191e;color:#e5ecf1;font:16px system-ui;margin:3rem auto;max-width:70rem;padding:0 1rem}
h1{font-size:clamp(1.5rem,5vw,3rem)} h2{font-size:1.2rem} article{border:1px solid #45535f;padding:1rem;margin:1rem 0}
dl{display:grid;grid-template-columns:minmax(10rem,1fr) 2fr;gap:.5rem}dd{margin:0;overflow-wrap:anywhere}
p,dt{color:#bcd0db}"""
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
"""

class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        port = self.server.server_address[1]
        if self.headers.get("Host") not in (f"127.0.0.1:{port}", f"localhost:{port}"):
            self.send_error(403)
            return
        routes = {"/": ("text/html", HTML), "/style.css": ("text/css", CSS),
                  "/viewer.js": ("text/javascript", SCRIPT)}
        if self.path == "/api/devices":
            mime, content = "application/json", json.dumps(inventory())
        elif self.path in routes:
            mime, content = routes[self.path]
        else:
            self.send_error(404)
            return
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
    args = parser.parse_args()
    if not 1 <= args.port <= 65535:
        parser.error("port must be between 1 and 65535")
    with ThreadingHTTPServer(("127.0.0.1", args.port), Handler) as server:
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
