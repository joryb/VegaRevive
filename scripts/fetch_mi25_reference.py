#!/usr/bin/env python3
"""Download and pin the disclosed community MI25 comparison sample."""
import hashlib
import io
import json
import zipfile
from pathlib import Path
from urllib.error import URLError
from urllib.request import Request, urlopen

root = Path(__file__).resolve().parents[1] / "firmware/reference"
item = json.loads((root / "SOURCES.json").read_text())["mi25_110w_community"]
request = Request(item["download"], headers={"User-Agent": "VegaRevive/1.0"})
try:
    with urlopen(request, timeout=30) as response:
        archive = response.read(2 * 1024 * 1024)
except URLError as exc:
    raise SystemExit(f"Reference download failed: {exc}") from exc
if hashlib.sha256(archive).hexdigest() != item["archive_sha256"]:
    raise SystemExit("Reference archive digest mismatch")
with zipfile.ZipFile(io.BytesIO(archive)) as package:
    member = package.getinfo(item["member"])
    if member.file_size != item["member_bytes"]:
        raise SystemExit("Unexpected reference ROM size")
    raw = package.read(member)
if hashlib.sha256(raw).hexdigest() != item["rom_sha256"]:
    raise SystemExit("Reference ROM digest mismatch")
output = root / item["local_path"]
if output.exists():
    if output.read_bytes() != raw:
        raise SystemExit("Existing reference differs. Preserve it and use a new path.")
else:
    with output.open("xb") as handle:
        handle.write(raw)
print(f"{item['rom_sha256']}  {output}")
