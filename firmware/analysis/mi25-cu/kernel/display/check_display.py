"""Report green MI25 connector status without saving monitor identifiers."""
from pathlib import Path
import json

pci = Path("/sys/bus/pci/devices/0000:06:00.0")
if (pci / "vbios_version").read_text().strip() != "113-D0513300-C104":
    raise SystemExit("Expected green MI25 at 06:00.0")
card, = (pci / "drm").glob("card[0-9]*")
params = Path("/sys/module/amdgpu/parameters")
dp = params / "vegarevive_green_dp"
report = {"test_parameter": dp.read_text().strip() if dp.exists() else "absent",
          "card": card.name, "connectors": []}
for port in sorted(Path("/sys/class/drm").glob(card.name+"-*")):
    edid = (port / "edid").read_bytes()
    report["connectors"].append({
        "port": port.name, "status": (port / "status").read_text().strip(),
        "enabled": (port / "enabled").read_text().strip(),
        "edid_length": len(edid),
        "edid_valid_blocks": len(edid) >= 128 and len(edid) == (1 + edid[126])*128
        and edid.startswith(bytes.fromhex("00ffffffffffff00"))
        and all(sum(edid[i:i+128]) % 256 == 0 for i in range(0,len(edid),128)),
        "modes": (port / "modes").read_text().splitlines()[:5]})
print(json.dumps(report, indent=2))
